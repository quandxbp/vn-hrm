from datetime import datetime, timedelta
import math
import pytz
import requests

from odoo import api, fields, models
from odoo.exceptions import UserError, ValidationError

from .review import LOCK, ReviewError, ReviewWait, file_name
from .retry_policy import next_window

TRANSIENT_HTTP = {'HTTP_429', 'HTTP_500', 'HTTP_502', 'HTTP_503', 'HTTP_504'}
SAFE_NETWORK = {'ConnectionError', 'ConnectTimeout', 'ReadTimeout', 'Timeout', 'ChunkedEncodingError'}
PRE_INFERENCE = {'drive_metadata', 'drive_download', 'upload_start', 'upload_query', 'upload_chunk', 'file_processing'}


class NightRecoveryConfig(models.Model):
    _inherit = 'edu.video.config'

    review_night_enabled = fields.Boolean('Tự phục hồi AI ban đêm', default=False)
    review_off_peak_only = fields.Boolean('Chỉ phân tích trong khung giờ ban đêm', default=False,
        help='Áp dụng cho yêu cầu mới, Retry All và phục hồi lỗi. Ban ngày vẫn chuẩn bị video.')
    review_night_start = fields.Float('Từ giờ (Việt Nam)', default=.5)
    review_night_end = fields.Float('Đến giờ (Việt Nam)', default=5.5)
    review_night_max_reports = fields.Integer('Tối đa báo cáo mỗi đêm', default=5)
    review_night_max_nights = fields.Integer('Tối đa đêm thử mỗi báo cáo', default=3)
    review_cooldown_until = fields.Datetime('Gemini tạm nghỉ đến', readonly=True, copy=False)
    review_next_inference_at = fields.Datetime('Lượt phân tích kế tiếp từ', readonly=True, copy=False)

    @api.constrains('review_night_start', 'review_night_end', 'review_night_max_reports', 'review_night_max_nights', 'review_off_peak_only',
                    'review_night_enabled', 'review_execution')
    def _check_night_settings(self):
        for config in self:
            if (config.review_night_enabled or config.review_off_peak_only) and config.review_execution != 'sync':
                raise ValidationError('Phục hồi ban đêm dùng chế độ trực tiếp (sync), không dùng Batch/Paid Tier.')
            if (not all(math.isfinite(v) and 0 <= v < 24 for v in (config.review_night_start, config.review_night_end))
                    or config.review_night_start == config.review_night_end
                    or not 1 <= config.review_night_max_reports <= 20
                    or not 1 <= config.review_night_max_nights <= 7):
                raise ValidationError('Khung giờ phải khác nhau trong 00:00–23:59; tối đa 1–20 báo cáo/đêm và 1–7 đêm/báo cáo.')


class ReviewNightRecovery(models.Model):
    _inherit = 'edu.session.review'

    night_recovery_count = fields.Integer('Số đêm đã phục hồi', readonly=True, copy=False)
    night_recovery_date = fields.Date('Đêm phục hồi gần nhất', readonly=True, copy=False)
    night_recovery_started = fields.Datetime(readonly=True, copy=False)
    night_recovery_active = fields.Boolean(readonly=True, copy=False)
    night_inference_calls = fields.Integer('Lượt gửi AI trong đêm', readonly=True, copy=False)
    night_next_at = fields.Datetime('Phục hồi ban đêm lúc', readonly=True, copy=False)
    night_status = fields.Selection([
        ('none','Chưa lên lịch'), ('waiting','Chờ ban đêm'), ('running','Đang phục hồi'),
        ('done','Đã phục hồi'), ('manual','Cần kiểm tra'), ('limit','Hết lượt phục hồi')],
        string='Phục hồi tự động', default='none', readonly=True, copy=False)
    night_history = fields.Json('Lịch sử phục hồi', readonly=True, copy=False)
    retry_after_seconds = fields.Integer(readonly=True, copy=False)
    daily_quota_exhausted = fields.Boolean(readonly=True, copy=False)
    wait_reason = fields.Text('Lý do chờ', readonly=True, copy=False)

    def _record_retry_metadata(self, status, delay, daily):
        if self:
            self.retry_after_seconds = delay
            self.daily_quota_exhausted = status == 429 and daily
        return super()._record_retry_metadata(status, delay, daily)

    def _night_allowed(self):
        config = self._config()
        neutralized = self.env['ir.config_parameter'].sudo().get_param('database.is_neutralized')
        return (str(neutralized).lower() not in ('true','1','yes') and config.review_night_enabled
                and config.review_enabled and bool(config.review_api_key) and config.review_execution == 'sync')

    def _safe_night_candidate(self):
        self.ensure_one()
        # Never resend an uncertain inference, saved response, old/superseded report,
        # cancelled lesson or locked week. A failed report is resumed, never duplicated.
        if (self.execution_mode != 'sync' or self.analysis_started or self.result_json or self.provider_response
                or self.session_id.state == 'cancel' or self.session_id.week_locked
                or not self.source_current or self.session_id.ai_review_id != self):
            return False
        return (self.last_error_type in TRANSIENT_HTTP and self.last_error_stage in PRE_INFERENCE | {'inference'}
                or self.last_error_type in SAFE_NETWORK and self.last_error_stage in PRE_INFERENCE
                # Legacy Drive setup errors may have been fixed since the failure.
                # With no metadata/upload yet, the worker must validate download
                # permissions, MIME type and limits before it can send anything to AI.
                or self.last_error_type == 'UserError' and self.last_error_stage == 'drive_metadata'
                and bool(self.part_ids) and all(not part.total_bytes for part in self.part_ids))

    def _retry_schedule(self, exc, attempts, retry):
        retry, due = super()._retry_schedule(exc, attempts, retry)
        if not self._night_allowed():
            return retry, due
        config, now = self._config(), fields.Datetime.now()
        if isinstance(exc, ReviewError) and exc.http_status in (429,500,502,503,504):
            minutes = 30 * min(4, 2 ** max(0, attempts - 1))
            cooldown = now + timedelta(seconds=max(minutes * 60, self.retry_after_seconds))
            if self.daily_quota_exhausted:
                zone = pytz.timezone('America/Los_Angeles')
                local = pytz.UTC.localize(now).astimezone(zone)
                reset = zone.localize(datetime.combine(local.date()+timedelta(days=1), datetime.min.time()))
                cooldown = max(cooldown, reset.astimezone(pytz.UTC).replace(tzinfo=None))
            # Capacity failures belong to this report. Only quota/rate-limit
            # responses pause Gemini calls for the whole account.
            if exc.http_status == 429:
                config.review_cooldown_until = max(config.review_cooldown_until or now, cooldown)
            if retry:
                due = max(due, cooldown)
        if self.night_recovery_active:
            if self.night_inference_calls >= 2:
                retry = False
            if retry:
                _, _, inside = next_window(due, config.review_night_start, config.review_night_end)
                if not inside:
                    due = next_window(due, config.review_night_start, config.review_night_end)[0]
        if not retry:
            transient = isinstance(exc, ReviewError) and exc.retry or isinstance(exc, requests.RequestException)
            if transient and not self.analysis_started and not self.result_json and not self.provider_response:
                future = next_window(now, config.review_night_start, config.review_night_end,
                                     after_today=self.night_recovery_active)[0]
                future = next_window(max(future,config.review_cooldown_until or now),
                                     config.review_night_start,config.review_night_end)[0]
                exhausted = self.night_recovery_count >= config.review_night_max_nights
                self.write({'night_status':'limit' if exhausted else 'waiting',
                            'night_next_at':False if exhausted else future})
            else:
                self.write({'night_status':'manual','night_next_at':False})
        if retry and self._night_window_required():
            due = next_window(due, config.review_night_start, config.review_night_end)[0]
        return retry, due

    def _night_window_required(self):
        """Per-report hook; an explicit manual request may waive only the window."""
        return self._config().review_off_peak_only

    def _gemini(self, method, path, **kwargs):
        if self.execution_mode == 'sync' and method == 'POST' and path.endswith(':generateContent'):
            config = self._config()
            due, _, inside = next_window(fields.Datetime.now(), config.review_night_start, config.review_night_end)
            if self._night_window_required() and not inside:
                # Recheck the clock immediately before network I/O as the worker
                # may have crossed the end of the window after reserving intent.
                raise ReviewWait(due)
            # Persist pacing with the request intent before any network I/O.
            self._config().review_next_inference_at = fields.Datetime.now() + timedelta(minutes=2)
            self._checkpoint()
        if self.night_recovery_active and method == 'POST' and path.endswith(':generateContent'):
            self.night_inference_calls += 1
            self._checkpoint()
        return super()._gemini(method, path, **kwargs)

    def _expired(self):
        if (self._config().review_off_peak_only and self.execution_mode == 'sync'
                and not self.analysis_started and not self.night_recovery_active):
            # A finite three-day queue lifetime allows three night windows;
            # waiting for the first window must not consume the whole TTL.
            return (self.manual_retry_at or self.create_date) < fields.Datetime.now() - timedelta(days=3)
        if self.night_recovery_active and self.night_recovery_started and not self.analysis_started:
            return self.night_recovery_started < fields.Datetime.now() - timedelta(hours=24)
        return super()._expired()

    def _step(self):
        self.session_id._check_week_unlocked()
        if self.night_recovery_active:
            config = self._config()
            due, _, inside = next_window(fields.Datetime.now(), config.review_night_start, config.review_night_end)
            if not self._night_allowed() or not inside:
                due = due if not inside else fields.Datetime.now()+timedelta(days=1)
                self.write({'state':'failed','next_attempt':due,'night_next_at':due,
                            'night_status':'manual' if self.analysis_started else 'waiting',
                            'cleanup_pending':False})
                return False
        config, now = self._config(), fields.Datetime.now()
        unknown = self.part_ids.filtered(lambda p: p._needs_metadata())
        pending = self.part_ids.filtered(lambda p: p.state != 'ready')[:1]
        drive_step = bool(unknown or pending and pending.state == 'download')
        quota_until = config.review_cooldown_until
        inference_until = config.review_next_inference_at
        # Drive preparation can proceed during quota waits; Gemini upload/poll/
        # inference waits. Ready reports yield to other due rows during pacing.
        if quota_until and quota_until > now and not drive_step:
            self.write({'next_attempt': quota_until, 'wait_reason':
                        'Chờ hạn mức Gemini; các video khác vẫn được chuẩn bị từ Drive.'})
            return False
        ready_for_inference = (self.execution_mode == 'sync' and self.state == 'analyzing'
                               and not pending and not unknown and not self.analysis_started)
        if ready_for_inference and config.review_off_peak_only:
            due, _, inside = next_window(now, config.review_night_start, config.review_night_end)
            if self._night_window_required() and not inside:
                self.write({'next_attempt': next_window(max(due, inference_until or due),
                            config.review_night_start, config.review_night_end)[0],
                            'wait_reason': 'Chờ khung giờ phân tích ban đêm (giờ Việt Nam).'})
                return False
            if (self.manual_retry_at or self.create_date) < now - timedelta(hours=20):
                for part in self.part_ids:
                    if part.input_source == 'youtube':
                        continue  # Public YouTube URLs have no expiring Files API reference.
                    try:
                        with self._gemini('GET', '/v1beta/' + file_name(part.gemini_name)):
                            pass
                    except ReviewError as exc:
                        if exc.http_status != 404:
                            raise
                        part.sudo().write({'state': 'download', 'total_bytes': 0, 'uploaded_bytes': 0,
                                          'upload_url': False, 'gemini_name': False, 'gemini_uri': False})
                        return True
        if (self.execution_mode == 'sync' and self.state == 'analyzing' and not pending and not unknown
                and not self.analysis_started and inference_until and inference_until > now):
            self.write({'next_attempt': inference_until, 'wait_reason':
                        'Chờ khoảng nghỉ giữa các lượt phân tích; hệ thống xử lý tuần tự.'})
            return False
        self.wait_reason = False
        return super()._step()

    def _night_recovery_candidates(self):
        return self.search([('state','=','failed')], order='id', limit=200)

    def _plan_and_admit_night(self, now):
        config = self._config()
        due, key, inside = next_window(now, config.review_night_start, config.review_night_end)
        used = self.search_count([('night_recovery_date','=',key)])
        for review in self._night_recovery_candidates():
            if review.session_id.ai_review_id != review:
                continue
            if not review._safe_night_candidate():
                review.write({'night_status':'manual','night_next_at':False})
                continue
            if review.night_recovery_count >= config.review_night_max_nights:
                review.write({'night_status':'limit','night_next_at':False})
                continue
            same_night = review.night_recovery_date == key
            planned = next_window(now, config.review_night_start, config.review_night_end, after_today=True)[0] if same_night or used >= config.review_night_max_reports else due
            review.write({'night_status':'waiting','night_next_at':planned,'cleanup_pending':False})
            if not inside or same_night or used >= config.review_night_max_reports:
                continue
            self.env.cr.execute('SELECT pg_try_advisory_xact_lock(%s,%s)',[LOCK,review.id])
            if not self.env.cr.fetchone()[0]:
                continue
            try:
                review.session_id._check_week_unlocked()
            except UserError:
                review.write({'night_status':'manual','night_next_at':False})
                continue
            review.invalidate_recordset()
            review.session_id.invalidate_recordset(['ai_review_id'])
            if review.state != 'failed' or not review._safe_night_candidate():
                continue
            # A cleaned/old Gemini file cannot be reused. Preserve progress metadata
            # before refreshing sources; local complete files are kept and verified.
            history = list(review.night_history or [])
            history.append({'at':str(now),'error_type':review.last_error_type,'error_stage':review.last_error_stage,
                            'error':(review.error or '')[:1000],
                            'attempts':review.attempts,'parts':[{'id':p.id,'state':p.state,
                            'uploaded_bytes':p.uploaded_bytes,'total_bytes':p.total_bytes,
                            'gemini_name':p.sudo().gemini_name} for p in review.part_ids]})
            old = review.create_date < now-timedelta(hours=20)
            refresh = review.part_ids.filtered(lambda p:(p.state in ('ready','waiting') and (old or not p.sudo().gemini_name))
                                                or old and p.state=='upload')
            refresh.write({'state':'download','upload_url':False,'gemini_name':False,'gemini_uri':False,
                           'uploaded_bytes':0,'total_bytes':0})
            review.write({'state':'queued','attempts':0,'next_attempt':False,'cleanup_pending':False,
                'night_recovery_count':review.night_recovery_count+1,'night_recovery_date':key,
                'night_recovery_started':now,'night_recovery_active':True,'night_inference_calls':0,
                'night_next_at':False,'night_status':'running','night_history':history})
            used += 1

    def _cron_process(self):
        if not self._night_allowed():
            return super()._cron_process()
        self.env.cr.execute('SELECT pg_try_advisory_lock(%s,0)',[LOCK])
        if not self.env.cr.fetchone()[0]:
            return
        try:
            config, now = self._config(), fields.Datetime.now()
            if not config.review_cooldown_until or config.review_cooldown_until <= now:
                self._plan_and_admit_night(now)
            self._checkpoint()
            result = super()._cron_process()  # same sequential lock, reentrant on this connection
            completed = self.search([('night_recovery_active','=',True),('state','=','done')])
            completed.write({'night_status':'done','night_next_at':False,'night_recovery_active':False})
            return result
        finally:
            self.env.cr.execute('SELECT pg_advisory_unlock(%s,0)',[LOCK])

    def _cleanup(self):
        if self._night_allowed() and self.state == 'failed' and self._safe_night_candidate() and self.night_recovery_count < self._config().review_night_max_nights:
            self.cleanup_pending = False
            return
        if self._config().review_cooldown_until and self._config().review_cooldown_until > fields.Datetime.now():
            self.cleanup_pending = True
            return
        return super()._cleanup()

    def _cron_cleanup(self):
        config = self._config()
        if self._night_allowed() and config.review_cooldown_until and config.review_cooldown_until > fields.Datetime.now():
            return
        return super()._cron_cleanup()

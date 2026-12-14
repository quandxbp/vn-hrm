"""A bounded, per-report exception to night scheduling, using the same worker."""
from datetime import timedelta

from odoo import api, fields, models
from odoo.exceptions import AccessError, UserError

from .review import LOCK


class ImmediateReview(models.Model):
    _inherit = 'edu.session.review'

    immediate_requested_at = fields.Datetime('Yêu cầu phân tích ngay lúc', readonly=True, copy=False)
    immediate_requested_by = fields.Many2one('res.users', 'Người yêu cầu phân tích ngay', readonly=True, copy=False)
    immediate_until = fields.Datetime('Ưu tiên ngoài giờ đến', readonly=True, copy=False, index=True)
    immediate_active = fields.Boolean('Ưu tiên phân tích ngay', compute='_compute_immediate_active')

    def _immediate_allowed(self):
        self.ensure_one()
        return bool(self.immediate_until and self.immediate_until > fields.Datetime.now()
            and self.execution_mode == 'sync' and self.state in ('queued', 'processing', 'analyzing'))

    @api.depends('immediate_until', 'execution_mode', 'state')
    def _compute_immediate_active(self):
        for review in self:
            review.immediate_active = review._immediate_allowed()

    def _night_window_required(self):
        return super()._night_window_required() and not self._immediate_allowed()

    @api.model
    def _next_due_review(self):
        urgent = self.sudo().search(self._due_review_domain() +
            [('immediate_until', '>', fields.Datetime.now()), ('execution_mode', '=', 'sync')],
            order='immediate_requested_at, id', limit=1)
        return urgent or super()._next_due_review()

    def _retry_schedule(self, exc, attempts, retry):
        if self.immediate_until:
            # An error ends this manual exception. Subsequent automatic retries
            # obey the ordinary night window, backoff and quota again.
            history = list(self.night_history or [])
            history.append({'at': str(fields.Datetime.now()), 'event': 'immediate_error',
                'error_type': type(exc).__name__, 'attempts': attempts})
            self.sudo().write({'immediate_until': False, 'night_history': history})
        return super()._retry_schedule(exc, attempts, retry)

    def action_analyze_now(self):
        self.ensure_one()
        self._manager()
        if self != self.session_id.ai_review_id:
            raise UserError('Hãy mở báo cáo mới nhất của buổi học để yêu cầu phân tích ngay.')
        return self.session_id.action_analyze_now()


class ImmediateSession(models.Model):
    _inherit = 'edu.session'

    def _check_immediate_access(self):
        self.ensure_one()
        if not self.env.user.has_group('edu_gvnn.group_edu_manager'):
            raise AccessError('Chỉ quản lý GVNN được yêu cầu phân tích ngay.')
        self.check_access_rights('write')
        self.check_access_rule('write')
        self._check_week_unlocked()
        if self.state == 'cancel' or not self._review_sources():
            raise UserError('Cần buổi học chưa nghỉ và có ít nhất một link Google Drive.')

    def action_analyze_now(self):
        self._check_immediate_access()
        selected = self.sudo().ai_review_id
        if selected.state == 'done':
            return selected.get_formview_action()
        wizard = self.env['edu.session.review.now.wizard'].create({'session_id': self.id})
        return {'type': 'ir.actions.act_window', 'name': 'Phân tích ngay',
            'res_model': wizard._name, 'res_id': wizard.id, 'view_mode': 'form', 'target': 'new'}

    def _request_immediate_review(self, model):
        self._check_immediate_access()
        self.invalidate_recordset(['ai_review_id', 'ai_review_ids'])
        current = self.ai_review_id.sudo()
        if current.state == 'done':
            return current
        config = self.env.ref('edu_video.config_default').sudo()
        neutralized = self.env['ir.config_parameter'].sudo().get_param('database.is_neutralized')
        if str(neutralized).lower() in ('true', '1', 'yes'):
            raise UserError('Bản dev đã tắt API thật; không chạy phân tích video trên database neutralized.')
        config._review_ready()
        if config.review_execution != 'sync':
            raise UserError('Phân tích ngay dùng chế độ trực tiếp (sync). Hãy kiểm tra cấu hình AI.')
        if model not in dict(config._review_model_choices()):
            raise UserError('Model không còn trong danh sách lựa chọn. Hãy mở lại hộp Phân tích ngay.')
        cron = self.env.ref('edu_session_review.cron_review').sudo()
        if not cron.active:
            raise UserError('Worker AI đang tạm dừng. Hãy nhờ quản trị viên bật lại trước khi phân tích ngay.')

        # Include historical unknown attempts, not just the currently displayed row.
        unknown = self.ai_review_ids.sudo().filtered(
            lambda r: r.analysis_started and not r.provider_response and not r.result_json)
        if unknown:
            raise UserError('Buổi học có yêu cầu đã gửi Gemini nhưng chưa rõ kết quả. Cần đối chiếu tác vụ cũ trước; không gửi lại tự động.')
        if current:
            self.env.cr.execute('SELECT pg_try_advisory_xact_lock(%s,%s)', [LOCK, current.id])
            if not self.env.cr.fetchone()[0]:
                raise UserError('Buổi học này đang được worker xử lý. Hãy chờ bước hiện tại hoàn tất rồi yêu cầu lại.')
            current.invalidate_recordset()
            if current.state in ('queued', 'processing', 'analyzing', 'failed'):
                if (current.execution_mode != 'sync' or current.analysis_started or current.provider_response
                        or current.result_json or not current.source_current or not current.part_ids):
                    raise UserError('Tác vụ hiện tại cần được đối chiếu trước khi chạy ngay; không ghi đè tiến độ hoặc phản hồi đã lưu.')
                if current.state == 'failed' and not current._retry_all_eligible():
                    raise UserError('Lỗi hiện tại chưa đủ điều kiện thử lại an toàn. Hãy kiểm tra phản hồi cũ trước.')
            if current._immediate_allowed():
                if current.model_name != model:
                    raise UserError('Buổi học đã được ưu tiên với model khác. Hãy chờ hoàn tất hoặc hủy tác vụ trước khi đổi model.')
                return current  # Double confirmation never duplicates/reset attempts.

        now = fields.Datetime.now()
        if current and current.state in ('queued', 'processing', 'analyzing', 'failed'):
            review = current
            was_failed = review.state == 'failed'
            old = (review.manual_retry_at or review.create_date) < now - timedelta(hours=20)
            refresh = review.part_ids.sudo().filtered(
                lambda p: old or p.state in ('ready', 'waiting') and not p.gemini_name)
            refresh.write({'state': 'download', 'total_bytes': 0, 'uploaded_bytes': 0,
                'upload_url': False, 'gemini_name': False, 'gemini_uri': False})
        else:
            review = self._queue_ai_review(force=True)
            was_failed = False
        history = list(review.night_history or [])
        history.append({'at': str(now), 'event': 'manual_immediate', 'user_id': self.env.uid,
            'previous_model': review.model_name, 'model': model, 'attempts': review.attempts,
            'error': (review.error or '')[:1000], 'error_type': review.last_error_type,
            'error_stage': review.last_error_stage})
        values = {'model_name': model, 'immediate_requested_at': now,
            'immediate_requested_by': self.env.uid, 'immediate_until': now + timedelta(hours=2),
            'manual_retry_at': now, 'next_attempt': now, 'wait_reason': False,
            'cleanup_pending': False, 'night_recovery_active': False, 'night_status': 'none',
            'night_next_at': False, 'night_history': history}
        if was_failed:
            values.update(state='queued', attempts=0, error=False, last_error_stage=False, last_error_type=False)
        review.sudo().write(values)
        cron._trigger()
        return review


class ImmediateReviewWizard(models.TransientModel):
    _name = 'edu.session.review.now.wizard'
    _description = 'Phân tích ngay một buổi học'

    session_id = fields.Many2one('edu.session', string='Buổi học', required=True, readonly=True)
    model_name = fields.Selection(selection='_model_choices', string='Model Gemini', required=True,
        default=lambda self: self.env.ref('edu_video.config_default').sudo().review_model)
    has_result = fields.Boolean(related='session_id.ai_review_done')

    @api.model
    def _model_choices(self):
        return self.env.ref('edu_video.config_default').sudo()._review_model_choices()

    def action_confirm(self):
        self.ensure_one()
        self.check_access_rights('write')
        self.check_access_rule('write')
        review = self.session_id._request_immediate_review(self.model_name)
        return review.get_formview_action()

"""'Tạo Video Highlight': cut the clips a manager picked into MP4 files (approved 14/12/2026).

Odoo streams only the needed Drive parts to Kim Worker (/v1/clips), the worker cuts with ffmpeg and
keeps the files for 30 days; Odoo stores no copy and passes a download through for managers. Never
writes to the report, its highlights, the session or payroll, and uses no AI request.

Cutting has its own queue, cron and advisory lock, so it does not wait for a review that is running.
"""
import hashlib
import json
import logging
import time
from datetime import datetime, timedelta

from odoo import api, fields, models
from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.addons.edu_session_review.models.report import clock, timestamp

from .highlight import duration_text, youtube_at
from .shadow import LOCK, STEP_SECONDS, ShadowError

_logger = logging.getLogger(__name__)
CLIP_LOCK = 1              # second advisory key; the review cron holds (LOCK, 0)
MIN_SECONDS, MAX_SECONDS, MAX_CLIPS = 5, 600, 5      # same limits as review_worker/clips.py
ERRORS = {'outside_video': 'mốc kết thúc vượt quá thời lượng video', 'cut_failed': 'không cắt được video',
          'disk': 'Kim Worker hết dung lượng', 'drive_changed': 'link Drive đã thay đổi',
          'drive_download_denied': 'tài khoản Drive không có quyền tải video',
          'drive_not_ready': 'video trên Drive chưa sẵn sàng',
          'drive_metadata_http_404': 'không tìm thấy video trên Drive', 'expired': 'quá thời gian chờ xử lý'}


def check_span(start, end):
    if not MIN_SECONDS <= end - start <= MAX_SECONDS:
        raise ValidationError('Đoạn %s → %s phải dài từ 5 giây đến 10 phút và kết thúc sau khi bắt đầu.' % (
            clock(start), clock(end)))


class SessionClipJob(models.Model):
    _name = 'edu.session.clip.job'
    _description = 'Yêu cầu cắt video highlight'
    _order = 'id desc'
    _rec_name = 'job_key'

    session_id = fields.Many2one('edu.session', 'Buổi học', required=True, readonly=True, index=True,
                                 ondelete='cascade')
    clip_ids = fields.One2many('edu.session.clip', 'job_id', 'Clip', readonly=True)
    requested_by = fields.Many2one('res.users', 'Người yêu cầu', readonly=True)
    job_key = fields.Char('Mã tác vụ worker', required=True, readonly=True, copy=False)
    source_signature = fields.Char(required=True, readonly=True)
    parts_json = fields.Json(readonly=True, copy=False)
    state = fields.Selection([('upload', 'Đang gửi video'), ('waiting', 'Đang cắt'), ('done', 'Xong'),
                              ('failed', 'Lỗi')], 'Trạng thái', default='upload', required=True, readonly=True,
                             index=True)
    uploaded_mb = fields.Integer('Đã gửi (MB)', readonly=True)
    total_mb = fields.Integer('Tổng (MB)', readonly=True)
    error = fields.Char('Lỗi', readonly=True)
    failures = fields.Integer(readonly=True)
    next_check = fields.Datetime(readonly=True)
    expires_at = fields.Datetime('Hết hạn', readonly=True)

    _sql_constraints = [('job_key_unique', 'unique(job_key)', 'Yêu cầu cắt video này vừa được gửi.')]

    def _path(self):
        return '/v1/clips/' + self.job_key

    def _spec(self):
        return {'parts': [{k: p[k] for k in ('number', 'size', 'md5')} for p in self.parts_json],
                'clips': [{'id': c.sequence, 'part': c.part, 'start': c.start_seconds, 'end': c.end_seconds}
                          for c in self.clip_ids.sorted('sequence')]}

    def _fail(self, code):
        self.write({'state': 'failed', 'error': code[:120]})
        self.clip_ids.filtered(lambda c: c.state == 'pending').write({'state': 'failed', 'error': code[:120]})

    def _upload(self, deadline):
        Shadow = self.env['edu.session.review.shadow'].sudo()
        if self.source_signature != self.session_id._review_signature():
            self._fail('drive_changed')
            return
        if not self.parts_json:
            wanted = set(self.clip_ids.mapped('part'))
            parts = Shadow._drive_parts([s for s in self.session_id._review_sources() if s['number'] in wanted])
            self.write({'parts_json': parts, 'total_mb': sum(p['size'] for p in parts) // 2 ** 20})
        complete, sent = Shadow._send_parts(self._path(), self._spec(), self.parts_json, deadline)
        self.uploaded_mb = sent // 2 ** 20
        if complete:
            Shadow._job(Shadow._worker('POST', self._path() + '/start'))
            self.state = 'waiting'

    def _poll(self):
        Shadow = self.env['edu.session.review.shadow'].sudo()
        job = Shadow._job(Shadow._worker('GET', self._path()))
        if job['state'] not in ('done', 'failed'):
            return
        result = job.get('result') or {}
        by_id = {item['id']: item for item in result.get('clips') or []}
        if not by_id:
            self._fail(job.get('error') or 'expired')
            return
        for clip in self.clip_ids:
            item = by_id.get(clip.sequence) or {'state': 'failed'}
            if item['state'] == 'done':
                clip.write({'state': 'done', 'size': item['size'], 'duration': item['duration'], 'error': False})
            else:
                clip.write({'state': 'failed', 'error': (item.get('error') or 'cut_failed')[:120]})
        expires = result.get('expires')
        self.write({'state': job['state'], 'error': job.get('error') or False,
                    'expires_at': datetime.utcfromtimestamp(int(expires)) if expires else False})

    def _advance(self, deadline):
        """One step. Every worker call is idempotent for the job key, so a lost answer is simply asked again."""
        self.ensure_one()
        try:
            if self.state == 'upload':
                self._upload(deadline)
            elif self.state == 'waiting':
                self._poll()
            if self.failures:
                self.write({'failures': 0, 'next_check': False})
        except (ShadowError, UserError) as exc:      # UserError: Drive not connected, bad link...
            code = getattr(exc, 'code', str(exc))
            _logger.warning('clip job %s step failed: %s', self.id, code if isinstance(exc, ShadowError) else 'UserError')
            if not getattr(exc, 'retry', True) or self.failures >= 5:
                self._fail(code)
            else:
                self.write({'failures': self.failures + 1, 'error': code[:120],
                            'next_check': fields.Datetime.now() + timedelta(minutes=2 ** self.failures)})

    @api.model
    def _cron_run(self):
        try:
            self.env['edu.session.review.shadow'].sudo()._ready()
        except UserError:
            return
        cr = self.env.cr
        cr.execute('SELECT pg_try_advisory_lock(%s, %s)', [LOCK, CLIP_LOCK])
        if not cr.fetchone()[0]:
            return
        try:
            jobs = self.search([('state', 'in', ('upload', 'waiting')), '|', ('next_check', '=', False),
                                ('next_check', '<=', fields.Datetime.now())], order='id')
            deadline = time.monotonic() + STEP_SECONDS
            for job in jobs.sorted(lambda j: (j.state != 'waiting', j.id)):     # quick polls first
                if job.state == 'upload' and time.monotonic() > deadline:
                    break
                job._advance(deadline)
                cr.commit()
        finally:
            cr.execute('SELECT pg_advisory_unlock(%s, %s)', [LOCK, CLIP_LOCK])


class SessionClip(models.Model):
    _name = 'edu.session.clip'
    _description = 'Video highlight'
    _order = 'job_id desc, sequence'
    _rec_name = 'label'

    job_id = fields.Many2one('edu.session.clip.job', 'Yêu cầu', required=True, readonly=True, index=True,
                             ondelete='cascade')
    session_id = fields.Many2one(related='job_id.session_id', store=True, index=True, string='Buổi học')
    sequence = fields.Integer('Số thứ tự', required=True, readonly=True)
    part = fields.Integer('Phần video', required=True, readonly=True)
    start_seconds = fields.Integer('Bắt đầu (giây)', readonly=True)
    end_seconds = fields.Integer('Kết thúc (giây)', required=True, readonly=True)
    reason = fields.Char('Lý do AI chọn', readonly=True)
    state = fields.Selection([('pending', 'Đang xử lý'), ('done', 'Xong'), ('failed', 'Lỗi')], 'Kết quả',
                             default='pending', required=True, readonly=True)
    error = fields.Char('Mã lỗi', readonly=True)
    size = fields.Integer('Dung lượng (byte)', readonly=True)
    duration = fields.Float('Thời lượng (giây)', readonly=True)
    expires_at = fields.Datetime(related='job_id.expires_at', string='Hết hạn')
    label = fields.Char('Đoạn', compute='_compute_label')
    status = fields.Char('Trạng thái', compute='_compute_status')
    downloadable = fields.Boolean(compute='_compute_status')
    retryable = fields.Boolean(compute='_compute_status')

    @api.depends('part', 'start_seconds', 'end_seconds')
    def _compute_label(self):
        for clip in self:
            clip.label = 'Phần %s · %s → %s (%s)' % (
                clip.part, clock(clip.start_seconds), clock(clip.end_seconds),
                duration_text(clip.end_seconds - clip.start_seconds))

    @api.depends('state', 'error', 'size', 'job_id.state', 'job_id.expires_at', 'job_id.uploaded_mb',
                 'job_id.total_mb')
    def _compute_status(self):
        now = fields.Datetime.now()
        for clip in self:
            job = clip.job_id
            clip.downloadable = bool(clip.state == 'done' and job.expires_at and job.expires_at > now)
            clip.retryable = clip.state != 'pending' and not clip.downloadable
            if clip.downloadable:
                clip.status = 'Xong · %s MB' % max(1, round(clip.size / 2 ** 20))
            elif clip.state == 'done':
                clip.status = 'Đã hết hạn, video đã được xóa'
            elif clip.state == 'failed':
                clip.status = 'Lỗi: %s' % ERRORS.get(clip.error, clip.error or 'không rõ')
            elif job.state == 'waiting':
                clip.status = 'Kim Worker đang cắt'
            elif job.uploaded_mb:
                clip.status = 'Đang gửi video: %s/%s MB' % (job.uploaded_mb, job.total_mb)
            else:
                clip.status = 'Đang chờ gửi video'

    def _file_name(self):
        """No student or teacher name: the file is meant to be shared."""
        return 'highlight-%s-phan%s-%s-%s.mp4' % (
            self.session_id.date, self.part, clock(self.start_seconds).replace(':', ''),
            clock(self.end_seconds).replace(':', ''))

    def _open_file(self, byte_range=None):
        """The worker's file as an open stream, or None when it is gone."""
        self.ensure_one()
        if not self.downloadable:
            return None
        answer = self.env['edu.session.review.shadow'].sudo()._worker(
            'GET', '/v1/clips/%s/files/%s' % (self.job_id.job_key, self.sequence), stream=True,
            headers={'Range': byte_range} if byte_range else {})
        if answer.status_code in (200, 206):
            return answer
        answer.close()
        if answer.status_code == 404:
            return None
        raise ShadowError('worker_http_%s' % answer.status_code)

    def action_download(self):
        self.ensure_one()
        if not self.downloadable:
            raise UserError('Clip chưa sẵn sàng hoặc đã hết hạn.')
        return {'type': 'ir.actions.act_url', 'url': '/edu-highlight/clip/%s' % self.id, 'target': 'new'}

    def action_retry(self):
        self.ensure_one()
        return self.session_id._request_clips(
            [(self.part, self.start_seconds, self.end_seconds, self.reason or '')], self.job_id.source_signature)


class SessionHighlightVideo(models.Model):
    _inherit = 'edu.session'

    highlight_video_ids = fields.One2many('edu.session.clip', 'session_id', 'Video highlight', readonly=True,
                                          groups='edu_gvnn.group_edu_manager')
    highlight_video_pending = fields.Boolean('Đang cắt video highlight', compute='_compute_highlight_video_pending',
                                             groups='edu_gvnn.group_edu_manager')

    @api.depends('highlight_video_ids.state')
    def _compute_highlight_video_pending(self):
        for session in self:
            session.highlight_video_pending = any(c.state == 'pending' for c in session.sudo().highlight_video_ids)

    def action_create_highlight_video(self):
        self.ensure_one()
        return self._open_highlight_video(self.sudo().ai_review_id)

    def _check_highlight_video_access(self):
        self.ensure_one()
        if not self.env.user.has_group('edu_gvnn.group_edu_manager'):
            raise AccessError('Chỉ quản lý GVNN được tạo video highlight.')
        self.check_access_rights('read')
        self.check_access_rule('read')

    def _open_highlight_video(self, review):
        self._check_highlight_video_access()
        review = review.sudo()
        if not review or review.session_id != self or review.state != 'done' or not review.highlight_json:
            raise UserError('Nhận xét AI này chưa có đoạn nổi bật. Hãy bấm "Tìm đoạn nổi bật" trước.')
        if review.source_signature != self._review_signature():
            raise UserError('Link Drive của buổi học đã thay đổi sau khi AI phân tích nên mốc thời gian có thể sai. '
                            'Hãy phân tích lại trước khi tạo video highlight.')
        wizard = self.env['edu.session.clip.wizard'].create({
            'session_id': self.id, 'review_id': review.id, 'source_signature': review.source_signature,
            'line_ids': [fields.Command.create({
                'part': item['part'], 'start': item['start'], 'end': item['end'],
                'ai_label': '%s → %s' % (item['start'], item['end']), 'reason': item.get('reason') or ''})
                for item in review.highlight_json]})
        return {'type': 'ir.actions.act_window', 'name': 'Tạo Video Highlight', 'res_model': wizard._name,
                'res_id': wizard.id, 'view_mode': 'form', 'views': [(False, 'form')], 'target': 'new'}

    def _request_clips(self, clips, signature):
        """Queue [(part, start, end, reason)]. A clip being cut or still downloadable is not cut twice."""
        self._check_highlight_video_access()
        self.env['edu.session.review.shadow'].sudo()._ready()
        if not self.env.ref('edu_review_shadow.cron_clips').sudo().active:
            raise UserError('Chức năng cắt video chưa được bật trên máy chủ này. Hãy nhờ quản trị viên kiểm tra.')
        if signature != self._review_signature():
            raise UserError('Link Drive của buổi học đã thay đổi nên mốc thời gian có thể sai. Hãy phân tích lại.')
        numbers = {source['number'] for source in self._review_sources()}
        Clip, Job = self.env['edu.session.clip'].sudo(), self.env['edu.session.clip.job'].sudo()
        usable = Clip.search([('session_id', '=', self.id), ('job_id.source_signature', '=', signature)]).filtered(
            lambda c: c.state == 'pending' or c.downloadable)
        known = {(c.part, c.start_seconds, c.end_seconds) for c in usable}
        new = []
        for part, start, end, reason in clips:
            check_span(start, end)
            if part not in numbers:
                raise UserError('Phần %s không còn link Drive.' % part)
            if (part, start, end) not in known:
                known.add((part, start, end))
                new.append((part, start, end, reason))
        if len(new) > MAX_CLIPS:
            raise UserError('Mỗi lần tạo tối đa %s clip.' % MAX_CLIPS)
        message = 'Các clip đã chọn đang được cắt hoặc đã sẵn sàng để tải.'
        if new:
            # The number of earlier requests makes a retry a new worker job; a double click gets the same key.
            payload = json.dumps([self.id, signature, [clip[:3] for clip in new],
                                  Job.search_count([('session_id', '=', self.id)])])
            Job.create({'session_id': self.id, 'source_signature': signature, 'requested_by': self.env.uid,
                        'job_key': 'clip-%s-%s' % (self.id, hashlib.sha256(payload.encode()).hexdigest()[:16]),
                        'clip_ids': [fields.Command.create({'sequence': n, 'part': part, 'start_seconds': start,
                                                            'end_seconds': end, 'reason': reason})
                                     for n, (part, start, end, reason) in enumerate(new, 1)]})
            message = 'Đã gửi %s clip cho Kim Worker. Theo dõi và tải ở mục Video highlight.' % len(new)
        self.invalidate_recordset(['highlight_video_ids'])
        return {'type': 'ir.actions.client', 'tag': 'display_notification', 'params': {
            'type': 'info', 'title': 'Tạo Video Highlight', 'message': message,
            'next': {'type': 'ir.actions.client', 'tag': 'soft_reload'}}}


class ReviewHighlightVideo(models.Model):
    _inherit = 'edu.session.review'

    highlight_video_ids = fields.One2many(related='session_id.highlight_video_ids', string='Video highlight')
    highlight_video_pending = fields.Boolean(related='session_id.highlight_video_pending')

    def action_create_highlight_video(self):
        self.ensure_one()
        return self.session_id._open_highlight_video(self)


class SessionClipWizard(models.TransientModel):
    _name = 'edu.session.clip.wizard'
    _description = 'Tạo Video Highlight'

    session_id = fields.Many2one('edu.session', 'Buổi học', required=True, readonly=True, ondelete='cascade')
    review_id = fields.Many2one('edu.session.review', 'Nhận xét AI', required=True, readonly=True, ondelete='cascade')
    source_signature = fields.Char(readonly=True)
    line_ids = fields.One2many('edu.session.clip.wizard.line', 'wizard_id', 'Các đoạn')

    def action_confirm(self):
        self.ensure_one()
        lines = self.line_ids.filtered('selected')
        if not lines:
            raise UserError('Hãy chọn ít nhất một đoạn để cắt.')
        durations = {part.number: part.duration for part in self.review_id.sudo().part_ids if part.duration}
        clips = []
        for line in lines:
            start, end = line._seconds()
            if line.part in durations and end > durations[line.part] + 1:
                raise ValidationError('Phần %s chỉ dài %s, không có mốc %s.' % (
                    line.part, clock(durations[line.part]), clock(end)))
            clips.append((line.part, start, end, line.reason or ''))
        return self.session_id._request_clips(clips, self.source_signature)


class SessionClipWizardLine(models.TransientModel):
    _name = 'edu.session.clip.wizard.line'
    _description = 'Đoạn cần cắt'

    wizard_id = fields.Many2one('edu.session.clip.wizard', required=True, ondelete='cascade')
    selected = fields.Boolean('Cắt', default=True)
    part = fields.Integer('Phần video', readonly=True)
    ai_label = fields.Char('AI đề xuất', readonly=True)
    start = fields.Char('Bắt đầu', required=True)
    end = fields.Char('Kết thúc', required=True)
    length = fields.Char('Thời lượng', compute='_compute_preview')
    preview_url = fields.Char('Xem thử', compute='_compute_preview')
    reason = fields.Char('Lý do AI chọn', readonly=True)

    def _seconds(self):
        self.ensure_one()
        try:
            start, end = timestamp((self.start or '').strip()), timestamp((self.end or '').strip())
        except ValueError:
            raise ValidationError('Nhập mốc theo dạng phút:giây, ví dụ 22:44 hoặc 75:30.')
        check_span(start, end)
        return start, end

    @api.depends('start', 'end', 'part', 'wizard_id.session_id')
    def _compute_preview(self):
        for line in self:
            session = line.wizard_id.session_id
            youtube = {s['number']: s['youtube'] for s in session._recording_parts()} if session else {}
            try:
                start, end = timestamp((line.start or '').strip()), timestamp((line.end or '').strip())
            except ValueError:
                line.length, line.preview_url = 'Sai định dạng', False
                continue
            line.length = duration_text(end - start) if end > start else 'Kết thúc phải sau bắt đầu'
            line.preview_url = youtube_at(youtube.get(line.part), start)

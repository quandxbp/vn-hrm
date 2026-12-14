from odoo import api, fields, models
from odoo.exceptions import UserError, ValidationError
from .job import JOB_STATES


class EduSession(models.Model):
    _inherit = 'edu.session'

    video_job_ids = fields.One2many('edu.video.job', 'session_id', 'Lịch sử upload video', groups='edu_gvnn.group_edu_manager')
    video_state = fields.Selection(JOB_STATES, compute='_compute_latest_video_job', string='Video YouTube', groups='edu_gvnn.group_edu_manager')

    @api.depends('video_job_ids', 'video_job_ids.state', 'google_drive_url', 'youtube_url',
                 'recording_part_ids.google_drive_url', 'recording_part_ids.youtube_url')
    def _compute_latest_video_job(self):
        for session in self:
            jobs = session.video_job_ids.filtered(
                lambda job: job.source_url == job._recording_target().google_drive_url)
            states = {'done' if job._recording_target().youtube_url else job.state for job in jobs}
            session.video_state = next((state for state in (
                'uncertain', 'failed', 'uploading', 'downloading', 'queued', 'cancelled', 'done')
                if state in states), False)

    def action_upload_youtube(self):
        if not self.env.user.has_group('edu_gvnn.group_edu_manager'):
            raise UserError('Chỉ quản lý GVNN được yêu cầu upload video.')
        for session in self:
            session.check_access_rights('write')
            session.check_access_rule('write')
            session._enqueue_video()
        return {'type': 'ir.actions.client', 'tag': 'display_notification', 'params': {
            'title': 'Video YouTube', 'message': 'Đã xếp hàng. Video sẽ được xử lý nền khi cấu hình cho phép.',
            'type': 'success', 'sticky': False}}

    def action_upload_youtube_bulk(self):
        """Queue selected lessons, or the current search domain when none are selected."""
        if not self.env.user.has_group('edu_gvnn.group_edu_manager'):
            raise UserError('Chỉ quản lý GVNN được yêu cầu upload video.')
        self.check_access_rights('write')
        if self:
            sessions = self.exists()
        elif 'active_domain' in self.env.context:
            sessions = self.search(self.env.context['active_domain'], order='id')
        else:
            raise UserError('Hãy chọn buổi học hoặc mở danh sách với bộ lọc trước khi đẩy YouTube.')
        sessions.check_access_rule('write')
        from .job import parse_drive_url
        Job = self.env['edu.video.job'].sudo()
        counts = {'created': 0, 'existing': 0, 'history': 0, 'invalid': 0, 'skipped': 0}
        for session in sessions.sorted('id'):
            if session.state == 'cancel':
                counts['skipped'] += 1
                continue
            try:
                session._check_week_unlocked()
            except UserError:
                counts['skipped'] += 1
                continue
            # Same lock used by individual uploads: repeated bulk clicks cannot duplicate jobs.
            self.env.cr.execute('SELECT id FROM edu_session WHERE id=%s FOR UPDATE', [session.id])
            session.invalidate_recordset(['google_drive_url', 'youtube_url', 'state', 'recording_part_ids'])
            if session.state == 'cancel':
                counts['skipped'] += 1
                continue
            sources = [session] + list(session.recording_part_ids)
            pending = [source for source in sources if source.google_drive_url and not source.youtube_url]
            if not pending:
                counts['skipped'] += 1
            for source in pending:
                try:
                    with self.env.cr.savepoint():
                        file_id, _ = parse_drive_url(source.google_drive_url)
                        previous = Job.search([('session_id', '=', session.id), ('file_id', '=', file_id)], limit=1)
                        if previous:
                            key = 'existing' if previous.state in ('queued', 'downloading', 'uploading') else 'history'
                            counts[key] += 1
                            continue
                        session._enqueue_video(target=source)
                    counts['created'] += 1
                except (UserError, ValidationError):
                    # Report counts only; URLs can contain private Drive resource keys.
                    counts['invalid'] += 1
        message = ('Đã xếp hàng %(created)s phần video mới; %(existing)s phần đang chờ/xử lý; '
                   '%(history)s phần có lịch sử cần kiểm tra; %(invalid)s link lỗi; '
                   'bỏ qua %(skipped)s buổi đã có YouTube/không có Drive/đã nghỉ/tuần đã khóa. '
                   'Theo dõi tại Xử lý Drive → YouTube.') % counts
        return {'type': 'ir.actions.client', 'tag': 'display_notification', 'params': {
            'title': 'Đẩy Youtube', 'message': message,
            'type': 'warning' if counts['history'] or counts['invalid'] else 'success' if counts['created'] else 'info',
            'sticky': bool(counts['history'] or counts['invalid'])}}

    video_upload_pending = fields.Boolean(compute='_compute_video_upload_pending', groups='edu_gvnn.group_edu_manager')

    @api.depends('google_drive_url', 'youtube_url', 'recording_part_ids.google_drive_url', 'recording_part_ids.youtube_url')
    def _compute_video_upload_pending(self):
        for session in self:
            session.video_upload_pending = any(p['drive'] and not p['youtube'] for p in session._recording_parts())

    def _enqueue_video(self, target=None):
        self.ensure_one()
        self._check_week_unlocked()
        if self.state == 'cancel':
            raise UserError('Cancelled lessons cannot be queued.')
        from .job import parse_drive_url
        self.env.cr.execute('SELECT id FROM edu_session WHERE id = %s FOR UPDATE', [self.id])
        Job = self.env['edu.video.job'].sudo()
        sources = [target] if target is not None else [self] + list(self.recording_part_ids)
        jobs = Job.browse()
        for source in sources:
            if not source.google_drive_url or source.youtube_url:
                continue
            file_id, resource_key = parse_drive_url(source.google_drive_url)
            part_id = source.id if source._name == 'edu.session.recording.part' else False
            existing = Job.search([('session_id', '=', self.id), ('file_id', '=', file_id)], limit=1)
            if existing:
                if existing.recording_part_id.id != part_id or existing.state in ('failed', 'cancelled', 'uncertain'):
                    raise UserError('This video already has upload history. Check its existing request before retrying.')
                jobs |= existing
            else:
                jobs |= Job.create({'session_id': self.id, 'recording_part_id': part_id,
                    'file_id': file_id, 'resource_key': resource_key, 'source_url': source.google_drive_url})
        if not jobs:
            raise UserError('No recording parts are waiting for YouTube upload.')
        return jobs

    def write(self, vals):
        if 'google_drive_url' in vals:
            for session in self:
                if vals['google_drive_url'] != session.google_drive_url and self.env['edu.video.job'].sudo().search_count([
                        ('session_id', '=', session.id), ('state', 'in', ['queued', 'downloading', 'uploading', 'failed', 'uncertain'])]):
                    raise UserError('Hãy hủy/kiểm tra yêu cầu video hiện tại trước khi thay link Drive.')
        return super().write(vals)


class RecordingPart(models.Model):
    _inherit = 'edu.session.recording.part'

    def _check_video_history(self):
        super()._check_video_history()
        if self.env['edu.video.job'].sudo().search_count([('recording_part_id', 'in', self.ids)]):
            raise UserError('This part has upload history. Keep its source link and contact the manager.')


class VideoWeekLock(models.Model):
    _inherit = 'edu.week'

    def _check_lock_ready(self):
        super()._check_lock_ready()
        sessions = self.env['edu.session'].sudo().search(self._session_domain())
        jobs = self.env['edu.video.job'].sudo().search([
            ('session_id', 'in', sessions.ids), ('state', 'in', ['queued', 'downloading', 'uploading'])])
        for job in jobs:
            self.env.cr.execute('SELECT pg_try_advisory_xact_lock(%s, %s)', [87421, job.id])
            if not self.env.cr.fetchone()[0]:
                raise UserError('Video đang xử lý. Chờ tới điểm an toàn trước khi khóa tuần.')
        if any(job.state in ('downloading', 'uploading') for job in jobs):
            raise UserError('Tuần còn video đang tải/upload. Chờ xử lý xong rồi khóa tuần; không hủy tác vụ đang chạy.')

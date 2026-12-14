from odoo import api, models
from odoo.addons.edu_video.models.public_schedule import add_drive_notice, drive_http_issue

from .report import clock


class TeacherScheduleReview(models.AbstractModel):
    _inherit = 'edu.public.schedule'

    @api.model
    def _get_values(self, teacher_name, week_number=None, editor=None):
        values = super()._get_values(teacher_name, week_number, editor=editor)
        values['review_enabled'] = bool(values['edit_mode'])
        return values

    def _schedule_row_flags(self, session, has_drive, has_youtube, *, include_review_metrics=False):
        flags = super()._schedule_row_flags(session, has_drive, has_youtube,
                                            include_review_metrics=include_review_metrics)
        if include_review_metrics:
            flags['review_metrics'] = session.ai_review_list_metrics or {}
        if session.state == 'done':
            review = session.ai_review_id
            if review.teaching_duration_warning:
                severity = review.teaching_duration_severity
                flags['teaching_note_severity'] = severity
                flags['teaching_note'] = 'Teaching under %s min (estimated %s). %s' % (
                    review.teaching_duration_minimum, clock(review.teaching_minutes * 60),
                    'Please check urgently.' if severity == 'danger' else 'Please check.')
        return flags

    def _schedule_drive_errors(self, sessions):
        notices = super()._schedule_drive_errors(sessions)
        for session in sessions.filtered(lambda item: item.state != 'cancel'):
            review = session.ai_review_id
            if (review.state != 'failed' or not review.source_current
                    or review.last_error_stage not in ('drive_metadata', 'drive_download')):
                continue
            error_type = review.last_error_type or ''
            status = error_type.removeprefix('HTTP_')
            if status.isdecimal() and error_type != status:
                issue = drive_http_issue(int(status))
            else:
                message = review.error or ''
                issue = next((code for prefix, code in (
                    ('Drive chưa sẵn sàng', 'unavailable'),
                    ('Tài khoản Drive không có quyền tải', 'download'),
                    ('File Drive không phải video', 'file'),
                    ('Tổng dung lượng video', 'size'),
                    ('Video Drive đã thay đổi', 'integrity'),
                    ('Hết thời gian chờ', 'timeout'),
                    ('Mất kết nối', 'service'),
                    ('Lỗi SSL', 'service'),
                ) if message.startswith(prefix)), None)
            add_drive_notice(notices, session.id, issue)
        return notices

    @api.model
    def _teacher_session_review(self, token, session_id):
        teacher = self._editor(token)
        if not teacher:
            return 403, {'message': 'This private teacher link is invalid or no longer available.'}
        try:
            if isinstance(session_id, bool):
                raise ValueError()
            session_id = int(session_id)
            if not 0 < session_id <= 2147483647:
                raise ValueError()
        except (TypeError, ValueError, OverflowError):
            return 404, {'message': 'Lesson not found.'}
        session = self.env['edu.session'].sudo().search([
            ('id', '=', session_id), ('teacher_id', '=', teacher.id)], limit=1)
        if not session:
            return 404, {'message': 'Lesson not found.'}
        payload = {'lesson': {
            'teacher': teacher.name, 'date': session.date.strftime('%d/%m/%Y'),
            'week': session.week_id.number or None,
            'time': '%s–%s' % (self._time(session.time_start), self._time(session.time_end)),
        }, 'state': 'missing'}
        review = session.ai_review_id
        if not review:
            return 200, payload
        payload['state'] = review.state
        if review.state != 'done':
            # Errors can contain internal provider/configuration details. Keep them in the backend.
            return 200, payload
        report = self.env['edu.session.review.english']._for_teacher(review)
        report.update(
            teaching_started_at=(review.teaching_started_at or '').replace('Phần ', 'Part ', 1),
            time_display=review.time_display if review.sufficient_data else 'Insufficient data',
            score_display=review.score_display if review.score_available else 'Score unavailable',
            ratio_display='%.1f%% of video duration' % review.teaching_percent if review.sufficient_data else '',
            sufficient_data=review.sufficient_data, score_available=review.score_available,
            score_total=review.score_total if review.score_available else None,
            interaction_level=review.interaction_level or '',
            completed_at=review.finished_at.isoformat() + 'Z' if review.finished_at else '',
            scores=[{'label': label, 'score': review[field], 'maximum': 2.5}
                    for field, label in [('score_content', 'Content'), ('score_instruction', 'Instruction'),
                                         ('score_interaction', 'Interaction'), ('score_management', 'Organisation')]]
                   if review.score_available else [],
            sources=[{'number': part.number, 'duration_seconds': part.duration,
                      'url': self._drive_link(part.source_url)} for part in review.part_ids],
        )
        payload.update(stale=not review.source_current, report=report)
        return 200, payload

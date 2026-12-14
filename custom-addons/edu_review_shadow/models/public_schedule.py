import re

from odoo import models
from odoo.addons.edu_video.models.public_schedule import add_drive_notice, drive_http_issue


class TeacherScheduleWorker(models.AbstractModel):
    _inherit = 'edu.public.schedule'

    def _schedule_drive_errors(self, sessions):
        notices = super()._schedule_drive_errors(sessions)
        sessions = sessions.filtered(lambda session: session.state != 'cancel')
        if not sessions:
            return notices
        signatures = {session.id: session._review_signature() for session in sessions}
        seen = set()
        jobs = self.env['edu.session.review.shadow'].sudo().search(
            [('session_id', 'in', sessions.ids), ('mode', 'in', ('official', 'highlight'))], order='id desc')
        for job in jobs:
            session_id = job.session_id.id
            key = (session_id, job.mode)
            if key in seen or job.source_signature != signatures[session_id]:
                continue
            seen.add(key)
            if job.state != 'failed':
                continue
            error = job.error or ''
            match = re.fullmatch(r'drive_(?:metadata|range)_http_(\d+)', error)
            issues = {'drive_download_denied': 'download', 'drive_not_downloadable': 'unavailable',
                      'drive_not_ready': 'file', 'drive_auth': 'auth', 'drive_short_read': 'integrity'}
            issue = drive_http_issue(int(match[1])) if match else issues.get(error)
            if error.startswith('drive_transport:'):
                issue = 'timeout' if 'Timeout' in error else 'service'
            add_drive_notice(notices, session_id, issue)
        return notices

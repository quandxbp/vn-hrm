import re

from odoo import models


DRIVE_MESSAGES = {
    'download': ('Download is disabled for this recording. In Google Drive, allow viewers to download the file.'),
    'sharing': ('Access denied by Google Drive (403). Check that Kim Academy can view and download the file.'),
    'missing': ('Google Drive could not find or access the file (404). Check that the file still exists and set General access to Anyone with the link, or share it with Kim Academy.'),
    'file': ('Google Drive did not provide a usable video file. Check that the recording is a video and has finished uploading.'),
    'size': ('The recording is empty or exceeds the size limit. Check the file size or split it into smaller video files.'),
    'unavailable': ('Google Drive could not provide a downloadable video. Check download permissions and make sure the file has finished uploading.'),
    'auth': ('Kim Academy’s Google Drive connection needs attention. Please contact Kim Academy.'),
    'quota': ('Google Drive temporarily limited downloads. Please try again later.'),
    'service': ('Google Drive could not complete the request. Please try again later.'),
    'timeout': ('The Google Drive connection timed out. Please try again later.'),
    'integrity': ('The download was incomplete or the recording changed during download. Check the file and try again.'),
}


def drive_http_issue(status, reason=''):
    if reason in ('downloadRestrictedForRevision', 'cannotDownloadFile', 'fileNotDownloadable'):
        return 'download'
    if status == 401:
        return 'auth'
    if status == 429 or reason in ('rateLimitExceeded', 'userRateLimitExceeded', 'downloadQuotaExceeded', 'quotaExceeded'):
        return 'quota'
    return {403: 'sharing', 404: 'missing', 410: 'missing'}.get(status, 'service')


def drive_job_issue(error):
    match = re.match(r'drive trả về HTTP (\d+)(?: \((\w+)\))?', error or '')
    if match:
        return drive_http_issue(int(match[1]), match[2])
    patterns = (
        ('Tài khoản Drive không có quyền tải', 'download'),
        ('File Drive không phải video', 'file'),
        ('File chưa sẵn sàng hoặc không có checksum', 'file'),
        ('Video rỗng hoặc vượt dung lượng', 'size'),
        ('Video Drive đã thay đổi hoặc tải lỗi checksum', 'integrity'),
    )
    return next((issue for prefix, issue in patterns if (error or '').startswith(prefix)), None)


def add_drive_notice(notices, session_id, issue, part=None):
    if not issue:
        return
    text = DRIVE_MESSAGES[issue]
    if part:
        text = 'Part %s: %s' % (part, text)
    messages = notices.setdefault(session_id, [])
    if text not in messages:
        messages.append(text)


class TeacherScheduleVideo(models.AbstractModel):
    _inherit = 'edu.public.schedule'

    def _schedule_drive_errors(self, sessions):
        notices = super()._schedule_drive_errors(sessions)
        sessions = sessions.filtered(lambda session: session.state != 'cancel')
        if not sessions:
            return notices
        seen = set()
        jobs = self.env['edu.video.job'].sudo().search([('session_id', 'in', sessions.ids)], order='id desc')
        for job in jobs:
            target = job._recording_target()
            key = (job.session_id.id, job.recording_part_id.id)
            if key in seen or target.youtube_url or (target.google_drive_url or '').strip() != (job.source_url or '').strip():
                continue
            seen.add(key)
            if job.state == 'failed':
                add_drive_notice(notices, job.session_id.id, drive_job_issue(job.error), job.part_number)
        return notices

"""Prefer an available public YouTube recording, before any inference is sent."""
import math
import re
from urllib.parse import parse_qs, urlsplit

import requests

from odoo import api, fields, models
from odoo.exceptions import UserError

VIDEOS_API = 'https://www.googleapis.com/youtube/v3/videos'


def youtube_id(url):
    """Canonicalize supported watch URLs; never fetch the supplied URL."""
    if not isinstance(url, str):
        return False
    try:
        parsed = urlsplit(url.strip())
        if (parsed.scheme not in ('http', 'https') or parsed.username or parsed.password
                or parsed.port not in (None, 80, 443)):
            return False
        host, path = (parsed.hostname or '').lower(), parsed.path.strip('/').split('/')
        if host == 'youtu.be' and len(path) == 1:
            value = path[0]
        elif host in ('youtube.com', 'www.youtube.com', 'm.youtube.com'):
            if path == ['watch']:
                values = parse_qs(parsed.query).get('v', [])
                value = values[0] if len(values) == 1 else ''
            elif len(path) == 2 and path[0] in ('shorts', 'embed', 'live'):
                value = path[1]
            else:
                return False
        else:
            return False
        return value if re.fullmatch(r'[A-Za-z0-9_-]{11}', value) else False
    except ValueError:
        return False


def duration_seconds(value):
    match = re.fullmatch(r'P(?:(\d+)D)?T(?:(\d+)H)?(?:(\d+)M)?(?:(\d+(?:\.\d+)?)S)?', str(value))
    if not match:
        return 0
    result = sum(float(n or 0) * factor for n, factor in zip(match.groups(), (86400, 3600, 60, 1)))
    return result if math.isfinite(result) and result > 0 else 0


class YouTubeReview(models.Model):
    _inherit = 'edu.session.review'

    # Existing reports retain Drive-only behavior on upgrade. Only new queue
    # requests explicitly opt in; no pending/unknown inference is migrated.
    source_policy = fields.Selection([('drive_only', 'Google Drive'),
        ('youtube_first', 'Ưu tiên YouTube, dự phòng Drive')], default='drive_only', readonly=True, copy=False)
    monitor_upload_percent = fields.Float(string='Chuẩn bị video (%)',
        help='Drive: tiến độ gửi file lên Gemini. YouTube: nguồn công khai đã sẵn sàng. '
             '100% chuẩn bị không có nghĩa đã có kết quả nhận xét.')

    @api.depends('state', 'part_ids', 'part_ids.total_bytes', 'part_ids.uploaded_bytes',
                 'part_ids.state', 'part_ids.input_source')
    def _compute_monitor_progress(self):
        super()._compute_monitor_progress()
        for review in self:
            youtube = review.part_ids.filtered(lambda p: p.input_source == 'youtube')
            if not youtube or review.state == 'done':
                continue
            drive = review.part_ids - youtube
            total = sum(drive.mapped('total_bytes'))
            received = sum(min(max(p.uploaded_bytes, 0), p.total_bytes) for p in drive)
            drive_fraction = received / total if total and all(p.total_bytes > 0 for p in drive) else 0
            prepared = len(youtube.filtered(lambda p: p.state == 'ready')) + len(drive) * drive_fraction
            review.monitor_upload_percent = min(100, 100 * prepared / len(review.part_ids))

    @api.depends('session_id.google_drive_url', 'session_id.recording_part_ids.google_drive_url', 'source_signature',
        'session_id.attendee_ids.student_id', 'session_id.attendee_ids.student_id.name_en',
        'session_id.attendee_ids.student_id.name_vi', 'session_id.time_start', 'session_id.time_end',
        'roster_snapshot', 'planned_minutes', 'prompt_version', 'part_ids.input_source', 'part_ids.youtube_source_url',
        'session_id.youtube_url', 'session_id.recording_part_ids.youtube_url')
    def _compute_source_current(self):
        super()._compute_source_current()
        for review in self:
            for part in review.part_ids.filtered(lambda p: p.input_source == 'youtube'):
                candidate = part._youtube_candidate()
                if not candidate or youtube_id(part.youtube_source_url) != candidate[0]:
                    review.source_current = False

    def _prepare_inference_sources(self):
        if self.analysis_started or self.provider_response or self.result_json:
            raise UserError('Yêu cầu cũ cần đối chiếu; không đổi nguồn hoặc gửi phân tích lại.')
        ready = super()._prepare_inference_sources()
        for part in self.part_ids.filtered(lambda p: p.input_source == 'youtube'):
            candidate = part._youtube_candidate()
            if not candidate or youtube_id(part.youtube_source_url) != candidate[0]:
                part._fallback_to_drive('Link YouTube đã thay đổi; dùng video Drive hiện tại.')
                ready = False
                continue
            info, note = part._public_youtube_metadata(candidate[0])
            if not info:
                part._fallback_to_drive(note)
                ready = False
            else:
                part.duration = info
                part.youtube_checked_at = fields.Datetime.now()
        if sum(self.part_ids.mapped('duration')) > self._config().review_max_minutes * 60:
            raise UserError('Tổng thời lượng vượt giới hạn phân tích đã cấu hình.')
        return ready


class YouTubeReviewPart(models.Model):
    _inherit = 'edu.session.review.part'

    input_source = fields.Selection([('drive', 'Google Drive'), ('youtube', 'YouTube')],
        string='Nguồn phân tích', default='drive', readonly=True, copy=False)
    youtube_source_url = fields.Char('YouTube dùng phân tích', readonly=True, copy=False)
    youtube_checked = fields.Boolean(readonly=True, copy=False)
    youtube_checked_at = fields.Datetime('Kiểm tra YouTube lúc', readonly=True, copy=False)
    source_note = fields.Char('Ghi chú nguồn', readonly=True, copy=False)

    def _youtube_candidate(self):
        self.ensure_one()
        session = self.review_id.session_id.sudo()
        source = next((p for p in session._recording_parts() if p['number'] == self.number), None)
        video = youtube_id(source['youtube']) if source else False
        if not video:
            return False
        # A retained old YouTube link must not override a replacement Drive file.
        jobs = session.video_job_ids.filtered(lambda j: youtube_id(j.video_url) == video)
        if jobs and self.sudo().file_id not in jobs.mapped('file_id'):
            return False
        return video, 'https://www.youtube.com/watch?v=' + video

    def _public_youtube_metadata(self, video):
        """Read metadata only, with the existing YouTube OAuth connection.

        Errors here are a pre-inference reason to use Drive, never permission to
        resubmit a Gemini request. Do not log URLs, tokens or provider responses.
        """
        config = self.review_id._config().sudo()
        note = 'Không xác nhận được YouTube công khai đã xử lý xong; dùng Google Drive.'
        try:
            for force in (False, True):
                token = config._token('youtube', force=force)
                with requests.get(VIDEOS_API, params={'part': 'status,contentDetails', 'id': video},
                        headers={'Authorization': 'Bearer ' + token}, timeout=(5, 15),
                        allow_redirects=False) as response:
                    if response.status_code == 401 and not force:
                        continue
                    if response.status_code != 200:
                        return False, note
                    items = response.json().get('items', [])
                if len(items) != 1 or items[0].get('id') != video:
                    return False, note
                status, content = items[0].get('status', {}), items[0].get('contentDetails', {})
                if status.get('privacyStatus') != 'public':
                    return False, 'YouTube không công khai; dùng Google Drive.'
                if status.get('uploadStatus') != 'processed':
                    return False, 'YouTube chưa xử lý xong; dùng Google Drive.'
                if content.get('regionRestriction') or content.get('contentRating', {}).get('ytRating') == 'ytAgeRestricted':
                    return False, note
                duration = duration_seconds(content.get('duration'))
                return (duration, '') if duration else (False, note)
        except (requests.RequestException, UserError, ValueError, TypeError, AttributeError):
            return False, note
        return False, note

    def _fallback_to_drive(self, note):
        review = self.review_id
        if review.analysis_started or review.provider_response or review.result_json:
            raise UserError('Không đổi nguồn sau khi đã gửi hoặc đã lưu phản hồi phân tích.')
        self.write({'input_source': 'drive', 'state': 'download', 'total_bytes': 0,
            'uploaded_bytes': 0, 'duration': 0, 'mime_type': False,
            'youtube_checked': True, 'source_note': note})

    def _metadata(self):
        review = self.review_id
        choose = review.source_policy == 'youtube_first' and review.execution_mode == 'sync'
        if choose and (not self.youtube_checked or self.input_source == 'youtube'):
            if review.analysis_started or review.provider_response or review.result_json:
                raise UserError('Yêu cầu đã gửi cần được đối chiếu; không chọn nguồn mới.')
            candidate = self._youtube_candidate()
            duration, note = self._public_youtube_metadata(candidate[0]) if candidate else (
                False, 'Chưa có YouTube phù hợp; dùng Google Drive.')
            self.write({'youtube_checked': True, 'youtube_checked_at': fields.Datetime.now()})
            if duration:
                self.write({'input_source': 'youtube', 'youtube_source_url': candidate[1],
                    'duration': duration, 'state': 'ready', 'mime_type': 'video/mp4',
                    'source_note': 'YouTube công khai, đã xử lý xong.', 'total_bytes': 0})
                return
            self._fallback_to_drive(note)
        return super()._metadata()

    def _needs_metadata(self):
        if self.input_source == 'youtube' and self.state == 'ready':
            return not self.duration
        return super()._needs_metadata()

    def _analysis_file_data(self):
        if self.input_source == 'youtube':
            return {'fileUri': self.youtube_source_url, 'mimeType': 'video/mp4'}
        return super()._analysis_file_data()

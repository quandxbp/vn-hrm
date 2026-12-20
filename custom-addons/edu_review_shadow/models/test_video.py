"""Tách bài Speaking Test, step 2 (18/12/2026): one video per student, cut by Kim Worker, published on YouTube.

Giáo vụ saves the segments, presses *Cắt video*, watches each cut, then presses *Đăng YouTube*. Kim Worker cuts
from the sources kept with the preview (/v1/splits/<key>/cuts), so no video is sent again. Odoo fetches each cut
and uploads it with the YouTube connection of edu_video into one playlist per session. Public, as decided on
15/12/2026 (the channel's privacy setting). Attendance, tuition and payroll are never touched.

A resumable YouTube session is saved before any byte is sent; a lost upload session ends as *uncertain* and is
never restarted without a manager checking the channel first (same rule as edu.video.job).
"""
import hashlib
import json
import logging
import os
import re
import shutil
import time
from datetime import timedelta
from pathlib import Path
from urllib.parse import urlparse

import requests

from odoo import api, fields, models
from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.tools import config as server_config
from odoo.addons.edu_video.models.job import CHUNK, TransferError

from .shadow import LOCK, ShadowError
from .test_split import ERRORS, position

_logger = logging.getLogger(__name__)
PUBLISH_LOCK = 3            # fourth advisory key: (LOCK, 2) is the split cron, this one the YouTube cron
STEP = 45                   # seconds of work per cron run, like edu.video.job
UNKNOWN = 'Unknown'        # name of a video whose student was not picked (18/12/2026)
LOCKED = ('queued', 'uploading', 'done', 'uncertain')
QUOTA = ('quotaExceeded', 'uploadLimitExceeded', 'dailyLimitExceeded', 'rateLimitExceeded')
YOUTUBE = 'https://www.googleapis.com/youtube/v3/'
CUT_ERRORS = {'cut_failed': 'Kim Worker không cắt được đoạn này', 'outside_video': 'mốc nằm ngoài video',
              'bad_length': 'đoạn phải dài từ 5 giây đến 30 phút', 'disk': 'Kim Worker hết dung lượng',
              'expired': 'bản xem trước đã hết hạn, video gốc trên Kim Worker đã bị xóa',
              'worker_job_missing': 'bản xem trước không còn trên Kim Worker',
              'worker_conflict:not_done': 'bản xem trước không còn trên Kim Worker'}
WEEKDAYS = ['Thứ Hai', 'Thứ Ba', 'Thứ Tư', 'Thứ Năm', 'Thứ Sáu', 'Thứ Bảy', 'Chủ Nhật']


def cut_key(signature, start_part, start_seconds, end_part, end_seconds):
    """Worker id of one cut: the same marks on the same Drive links give the same file."""
    marks = [signature or '', int(start_part), round(float(start_seconds), 1), int(end_part), round(float(end_seconds), 1)]
    return hashlib.sha256(json.dumps(marks).encode()).hexdigest()[:16]


def _clean(text):
    return ' '.join((text or '').split())


class SessionTestVideo(models.Model):
    _name = 'edu.session.test.video'
    _description = 'Video bài Speaking Test của một học sinh'
    _order = 'session_id, start_part, start_seconds, id'
    _rec_name = 'title'

    session_id = fields.Many2one('edu.session', 'Buổi học', required=True, readonly=True, index=True,
                                 ondelete='restrict')
    split_job_id = fields.Many2one('edu.session.split.job', 'Bản xem trước', readonly=True, ondelete='set null')
    job_key = fields.Char('Mã tác vụ worker', readonly=True)
    # Empty when giáo vụ did not pick the student (18/12/2026): the video is then named Unknown.
    student_id = fields.Many2one('edu.student', 'Học sinh', readonly=True, ondelete='restrict')
    start_part = fields.Integer('Phần bắt đầu', required=True, readonly=True)
    start_seconds = fields.Float('Bắt đầu (giây)', digits=(10, 1), required=True, readonly=True)
    end_part = fields.Integer('Phần kết thúc', required=True, readonly=True)
    end_seconds = fields.Float('Kết thúc (giây)', digits=(10, 1), required=True, readonly=True)
    source_signature = fields.Char(readonly=True)
    cut_key = fields.Char('Mã đoạn cắt', required=True, readonly=True, index=True)
    state = fields.Selection([('cutting', 'Đang cắt'), ('cut', 'Đã cắt'), ('queued', 'Chờ đăng YouTube'),
                              ('uploading', 'Đang đăng YouTube'), ('done', 'Đã đăng YouTube'), ('failed', 'Lỗi'),
                              ('uncertain', 'Cần kiểm tra YouTube')], 'Trạng thái', default='cutting',
                             required=True, readonly=True, index=True)
    cut_sent = fields.Boolean(readonly=True, copy=False)
    cut_size = fields.Float('Dung lượng (byte)', digits=(20, 0), readonly=True)
    cut_duration = fields.Float('Thời lượng (giây)', readonly=True)
    title = fields.Char('Tiêu đề YouTube', readonly=True)
    description = fields.Text('Mô tả YouTube', readonly=True)
    upload_url = fields.Char(groups='base.group_no_one', copy=False)
    channel_id = fields.Char('Channel ID', readonly=True)
    uploaded_bytes = fields.Float('Đã gửi (byte)', digits=(20, 0), readonly=True)
    video_url = fields.Char('Video YouTube', readonly=True)
    playlist_state = fields.Selection([('pending', 'Chờ thêm vào playlist'), ('done', 'Đã vào playlist'),
                                       ('failed', 'Lỗi playlist')], 'Playlist', readonly=True)
    playlist_item_id = fields.Char(readonly=True)
    error = fields.Char('Lỗi', readonly=True)
    attempts = fields.Integer(readonly=True)
    next_attempt = fields.Datetime(readonly=True)
    requested_by = fields.Many2one('res.users', 'Người cắt', readonly=True)
    published_by = fields.Many2one('res.users', 'Người đăng', readonly=True)
    finished_at = fields.Datetime('Đăng xong', readonly=True)

    _sql_constraints = [('session_cut_unique', 'unique(session_id, cut_key)', 'Đoạn này đã có video.')]

    # ------------------------------------------------------------------ texts
    def _student_name(self):
        student = self.student_id
        if not student:
            return UNKNOWN
        return _clean(student.name_en or student.name_vi or student.name).title()

    def _teacher_label(self):
        teacher = self.session_id.teacher_id
        salutation = {'mr': 'MR', 'ms': 'MS'}.get(teacher.teaching_title, '')
        return ' '.join(filter(None, [salutation, _clean(teacher.name).upper()]))

    def _youtube_title(self):
        session = self.session_id
        title = 'KIMENGLISH - SPEAKING TEST - %s - %s (%s)' % (
            self._teacher_label(), self._student_name(), session.date.strftime('%d/%m/%Y') if session.date else '?')
        if len(title) > 100 or '<' in title or '>' in title:
            raise UserError('Tiêu đề YouTube "%s" dài quá 100 ký tự hoặc có dấu < >. Hãy kiểm tra tên học sinh '
                            'và giáo viên.' % title)
        return title

    def _youtube_description(self):
        session = self.session_id
        when = ('%s, %s' % (WEEKDAYS[session.date.weekday()], session.date.strftime('%d/%m/%Y'))
                if session.date else 'Chưa cập nhật')
        return (
            f'Bài Speaking Test của {self._student_name()} cùng {self._teacher_label()} tại Kim Academy — {when}.\n'
            'Video được tách từ buổi kiểm tra để học viên và phụ huynh xem lại.\n\n'
            'KHÁM PHÁ KIM ACADEMY\n'
            'Thông tin chương trình học: https://kimacademy.uk/\n\n'
            '#KimAcademy #HocTiengAnh #SpeakingTest\n\n'
            '--------------------------------------\n'
            '► FOLLOW KIM ACADEMY OFFICIAL:\n'
            'YouTube: https://www.youtube.com/@YURYONG90\n'
            'Facebook: https://www.facebook.com/mskim.kimacademy\n'
            'Email: kimacademy.edu@gmail.com\n\n'
            '© Bản quyền thuộc về Kim Academy Official ☞ Do not Reup\n'
            '© Copyright by Kim Academy Official ☞ Do not Reup'
        )

    def _label(self):
        return '%s · %s → %s' % (self.student_id.name or UNKNOWN, position(self.start_part, self.start_seconds),
                                 position(self.end_part, self.end_seconds))

    def _status(self):
        """One short line for the editor."""
        self.ensure_one()
        if self.state == 'cutting':
            return 'Kim Worker đang cắt' if self.cut_sent else 'Chờ gửi yêu cầu cắt'
        if self.state == 'cut':
            return 'Đã cắt (%s), chưa đăng' % _minutes(self.cut_duration)
        if self.state in ('queued', 'uploading') and self.error == 'quota':
            return 'Hết hạn mức YouTube hôm nay, tự đăng tiếp sau 15:10'
        if self.state == 'queued':
            return 'Chờ đăng YouTube'
        if self.state == 'uploading':
            percent = int(100 * self.uploaded_bytes / self.cut_size) if self.cut_size else 0
            return 'Đang đăng YouTube %s%%' % percent
        if self.state == 'done':
            if self.playlist_state == 'failed':
                return 'Đã đăng; chưa vào playlist: %s' % (self.error or 'lỗi')
            return 'Đã đăng YouTube'
        if self.state == 'uncertain':
            return 'Cần kiểm tra kênh YouTube: %s' % (self.error or 'chưa rõ kết quả')
        return 'Lỗi: %s' % (CUT_ERRORS.get(self.error) or ERRORS.get(self.error) or self.error or 'không rõ')

    def _editor_row(self):
        self.ensure_one()
        return {'id': self.id, 'state': self.state, 'status': self._status(), 'url': self.video_url or False,
                'cut_url': ('/edu-test-split/cut/%s' % self.id) if self.state in ('cut', 'queued') else False,
                'locked': self._locked(), 'can_retry': self.state == 'failed',
                'can_restart': self.state == 'uncertain'}

    def _locked(self):
        """A video on (or on its way to) YouTube keeps its segment: marks and student cannot change any more."""
        return self.state in LOCKED or bool(self.sudo().upload_url)

    # ------------------------------------------------------------------ cutting (split cron)
    @api.model
    def _cron_cuts(self):
        """Send new cut requests and read the results. Called by the split cron under its lock."""
        cutting = self.search([('state', '=', 'cutting')], order='id')
        for job in cutting.split_job_id:
            videos = cutting.filtered(lambda v: v.split_job_id == job)
            try:
                if not job._available():
                    videos.write({'state': 'failed', 'error': 'expired'})
                elif videos.filtered(lambda v: not v.cut_sent):
                    job._request_cuts(videos.filtered(lambda v: not v.cut_sent))
                    videos.cut_sent = True
                else:
                    job._poll_cuts(videos)
            except ShadowError as exc:
                if exc.code == 'worker_conflict:busy' or exc.retry:
                    _logger.info('split job %s cuts wait: %s', job.id, exc.code)    # asked again next minute
                else:
                    videos.write({'state': 'failed', 'error': exc.code[:120]})
            self.env.cr.commit()
        orphans = cutting.filtered(lambda v: not v.split_job_id)
        if orphans:
            orphans.write({'state': 'failed', 'error': 'worker_job_missing'})

    # ------------------------------------------------------------------ publishing (own cron)
    def _folder(self):
        db_key = hashlib.sha256(self.env.cr.dbname.encode()).hexdigest()[:20]
        folder = Path(server_config['data_dir']) / 'edu_test_video' / db_key
        folder.mkdir(parents=True, exist_ok=True, mode=0o700)
        return folder

    def _path(self):
        return self._folder() / ('%s.mp4' % self.id)

    def _cleanup(self):
        try:
            self._path().unlink(missing_ok=True)
        except OSError:
            _logger.warning('Could not remove the temporary cut of test video %s', self.id)

    def _checkpoint(self):
        # Only the cron entry point calls this in production. Tests replace this method.
        self.env.cr.commit()

    def _request(self, method, url, **kwargs):
        try:
            return self.env['edu.video.job'].sudo()._request('youtube', method, url, **kwargs)
        except TransferError as exc:
            if self.sudo().upload_url and exc.status in (404, 410):
                raise TransferError('Phiên upload đã hết hạn. Kiểm tra kênh YouTube trước khi đăng lại để tránh '
                                    'trùng video.', uncertain=True) from exc
            raise

    def _fetch(self):
        """Copy the cut from Kim Worker to the Odoo disk (whole file, then rename)."""
        job = self.split_job_id
        if not job or job.job_key != self.job_key or not job.expires_at or job.expires_at <= fields.Datetime.now():
            raise TransferError('Bản cắt đã hết hạn trên Kim Worker. Hãy tạo lại bản xem trước rồi cắt lại.')
        path = self._path()
        if path.exists() and path.stat().st_size == int(self.cut_size):
            return
        if shutil.disk_usage(path.parent).free < self.cut_size + 512 * 1024 ** 2:
            raise TransferError('Máy chủ Odoo không đủ dung lượng trống để nhận video.')
        Shadow = self.env['edu.session.review.shadow'].sudo()
        answer = Shadow._worker('GET', '%s/cuts/%s' % (job._path(), self.cut_key), stream=True, timeout=(10, 300))
        tmp = path.with_suffix('.tmp')
        try:
            if answer.status_code == 404:
                raise TransferError('Bản cắt không còn trên Kim Worker. Hãy cắt lại đoạn này.')
            if answer.status_code != 200:
                raise TransferError('Kim Worker trả về HTTP %s.' % answer.status_code, retry=True)
            with tmp.open('wb') as output:
                for block in answer.iter_content(1024 * 1024):
                    output.write(block)
                output.flush()
                os.fsync(output.fileno())
        finally:
            answer.close()
        if tmp.stat().st_size != int(self.cut_size):
            tmp.unlink(missing_ok=True)
            raise TransferError('Nhận video từ Kim Worker bị thiếu dữ liệu.', retry=True)
        os.replace(tmp, path)

    def _start_upload(self, config):
        with self._request('GET', YOUTUBE + 'channels', params={'part': 'snippet', 'mine': 'true'}) as response:
            items = response.json().get('items', [])
        if len(items) != 1 or items[0]['id'] != config.channel_id:
            raise TransferError('Quyền Google hiện tại không thuộc kênh đã xác nhận. Hãy kết nối lại YouTube.')
        # No content goes with this POST. The session is saved BEFORE any video byte is sent.
        with self._request('POST', 'https://www.googleapis.com/upload/youtube/v3/videos',
                           params={'uploadType': 'resumable', 'part': 'snippet,status', 'notifySubscribers': 'false'},
                           json={'snippet': {'title': self.title, 'description': self.description, 'categoryId': '27',
                                             'defaultLanguage': config.metadata_language,
                                             'defaultAudioLanguage': config.audio_language},
                                 'status': {'privacyStatus': config.privacy, 'selfDeclaredMadeForKids': False}},
                           headers={'X-Upload-Content-Length': str(int(self.cut_size)),
                                    'X-Upload-Content-Type': 'video/mp4'}, allow_redirects=False) as response:
            url = response.headers.get('Location', '')
        parsed = urlparse(url)
        if (parsed.scheme != 'https' or parsed.hostname != 'www.googleapis.com' or parsed.username
                or parsed.password or parsed.port not in (None, 443)):
            raise TransferError('Google trả về địa chỉ upload không hợp lệ.')
        self.sudo().write({'upload_url': url, 'channel_id': config.channel_id})
        self._checkpoint()

    def _offset(self, response, total):
        value = response.headers.get('Range', '')
        match = re.fullmatch(r'bytes=0-(\d+)', value) if value else None
        if value and not match:
            raise TransferError('YouTube trả về tiến độ không hợp lệ.', uncertain=True)
        offset = int(match.group(1)) + 1 if match else 0
        if offset > total:
            raise TransferError('Tiến độ YouTube vượt dung lượng video.', uncertain=True)
        return offset

    def _send(self, config, deadline):
        if not self.sudo().upload_url:
            self._start_upload(config)
        url, total = self.sudo().upload_url, int(self.cut_size)
        while time.monotonic() < deadline:
            # Ask Google after every interruption; the saved offset is not trusted.
            with self._request('PUT', url, data=b'', headers={'Content-Length': '0', 'Content-Range': 'bytes */%s' % total},
                               allow_redirects=False) as response:
                if response.status_code in (200, 201):
                    return self._complete(response.json())
                offset = self._offset(response, total)
            path = self._path()
            if not path.exists() or path.stat().st_size != total:
                raise TransferError('Thiếu file tạm để tiếp tục upload. Kiểm tra kết quả trên YouTube trước.',
                                    uncertain=True)
            with path.open('rb') as source:
                source.seek(offset)
                data = source.read(CHUNK)
            if not data:
                raise TransferError('Google đã nhận đủ dữ liệu nhưng chưa trả kết quả. Kiểm tra lại ở lần sau.', retry=True)
            with self._request('PUT', url, data=data, allow_redirects=False, headers={
                    'Content-Type': 'video/mp4',
                    'Content-Range': 'bytes %s-%s/%s' % (offset, offset + len(data) - 1, total)}) as response:
                if response.status_code in (200, 201):
                    return self._complete(response.json())
                self.uploaded_bytes = self._offset(response, total)
            self._checkpoint()

    def _complete(self, info):
        video_id = info.get('id', '')
        if not re.fullmatch(r'[A-Za-z0-9_-]{11}', video_id):
            raise TransferError('YouTube chưa trả về ID video hợp lệ. Cần kiểm tra trên kênh.', uncertain=True)
        self.sudo().write({'state': 'done', 'video_url': 'https://youtu.be/' + video_id, 'upload_url': False,
                           'uploaded_bytes': self.cut_size, 'finished_at': fields.Datetime.now(), 'error': False,
                           'playlist_state': 'pending', 'attempts': 0, 'next_attempt': False})
        self._checkpoint()
        self._cleanup()

    def _save_playlist(self, playlist_id, title):
        """These two fields carry no hours, attendance or rate, so a closed payroll or a locked week must not refuse
        them (user, 20/12/2026). The plain ORM write skips the locks of edu.session.write for this call only: no
        context key or public method opens them for anything else."""
        models.BaseModel.write(self.session_id.sudo(),
                               {'test_playlist_id': playlist_id, 'test_playlist_title': title})

    def _playlist(self, config):
        """The session's playlist: saved id, else one on the channel with the same title (a create whose answer
        was lost), else a new one."""
        session = self.session_id.sudo()
        if session.test_playlist_id:
            return session.test_playlist_id
        title = 'KIMENGLISH - SPEAKING TEST - %s - %s' % (
            self._teacher_label(), session.date.strftime('%d/%m/%Y') if session.date else '?')
        if len(title) > 150 or '<' in title or '>' in title:
            raise UserError('Tên playlist không hợp lệ: %s' % title)
        page = None
        for _round in range(20):
            params = {'part': 'snippet', 'mine': 'true', 'maxResults': 50}
            if page:
                params['pageToken'] = page
            with self._request('GET', YOUTUBE + 'playlists', params=params) as response:
                data = response.json()
            for item in data.get('items', []):
                if item.get('snippet', {}).get('title') == title:
                    self._save_playlist(item['id'], title)
                    return item['id']
            page = data.get('nextPageToken')
            if not page:
                break
        with self._request('POST', YOUTUBE + 'playlists', params={'part': 'snippet,status'},
                           json={'snippet': {'title': title, 'defaultLanguage': config.metadata_language,
                                             'description': 'Các bài Speaking Test tại Kim Academy.\n' + title},
                                 'status': {'privacyStatus': config.privacy}}) as response:
            playlist_id = response.json().get('id', '')
        if not re.fullmatch(r'[A-Za-z0-9_-]{10,100}', playlist_id):
            raise TransferError('YouTube chưa trả ID playlist hợp lệ.', retry=True)
        self._save_playlist(playlist_id, title)
        self._checkpoint()
        return playlist_id

    def _add_to_playlist(self, config):
        if not config.playlist_authorized:
            raise UserError('Cần kết nối lại YouTube và cấp thêm quyền quản lý playlist.')
        playlist_id = self._playlist(config)
        video_id = self.video_url.rsplit('/', 1)[-1]
        with self._request('GET', YOUTUBE + 'playlistItems', params={
                'part': 'snippet', 'playlistId': playlist_id, 'videoId': video_id, 'maxResults': 5}) as response:
            existing = response.json().get('items', [])
        if existing:
            item_id = existing[0]['id']
        else:
            with self._request('POST', YOUTUBE + 'playlistItems', params={'part': 'snippet'}, json={'snippet': {
                    'playlistId': playlist_id, 'resourceId': {'kind': 'youtube#video', 'videoId': video_id}}}) as response:
                item_id = response.json().get('id', '')
        self.write({'playlist_state': 'done', 'playlist_item_id': item_id or False, 'error': False, 'attempts': 0,
                    'next_attempt': False})

    def _step(self, config, deadline):
        if self.state == 'queued':
            self._fetch()
            self.write({'state': 'uploading', 'error': False})
            self._checkpoint()
        if self.state == 'uploading':
            self._send(config, deadline)
        if self.state == 'done' and self.playlist_state == 'pending':
            try:
                self._add_to_playlist(config)
            except TransferError as exc:
                if exc.reason != 'playlistNotFound':
                    raise
                # YouTube may not know a playlist yet seconds after creating it (session 986, 20/12/2026).
                raise TransferError('YouTube chưa nhận ra playlist của buổi này (playlistNotFound).', retry=True,
                                    status=exc.status, reason=exc.reason) from exc

    @staticmethod
    def _quota_until():
        """YouTube quotas restart at midnight Pacific time; 08:10 UTC is after it all year."""
        now = fields.Datetime.now()
        restart = now.replace(hour=8, minute=10, second=0, microsecond=0)
        return restart if restart > now else restart + timedelta(days=1)

    @api.model
    def _cron_publish(self):
        config = self.env.ref('edu_video.config_default').sudo()
        if not config.processing_enabled:
            return
        try:
            config._ready()
            self.env['edu.session.review.shadow'].sudo()._ready()
        except UserError:
            return
        cr = self.env.cr
        cr.execute('SELECT pg_try_advisory_lock(%s, %s)', [LOCK, PUBLISH_LOCK])
        if not cr.fetchone()[0]:
            return
        try:
            deadline = time.monotonic() + STEP
            now = fields.Datetime.now()
            if self.sudo().search_count([('error', '=', 'quota'), ('next_attempt', '>', now)]):
                return      # the quota is the channel's: every video waits for it
            videos = self.sudo().search(['|', ('state', 'in', ('queued', 'uploading')), '&', ('state', '=', 'done'),
                                         ('playlist_state', '=', 'pending'), '|', ('next_attempt', '=', False),
                                         ('next_attempt', '<=', now)])
            # In segment order, so the playlist follows the test; a started upload first.
            for video in videos.sorted(lambda v: (v.state != 'uploading', v.session_id.id, v.start_part,
                                                  v.start_seconds)):
                if time.monotonic() > deadline:
                    break
                config.invalidate_recordset()
                if not config.processing_enabled:
                    break
                if video.channel_id and video.channel_id != config.channel_id:
                    video.write({'state': 'uncertain', 'error': 'Kênh YouTube đã đổi giữa chừng.'})
                    cr.commit()
                    continue
                try:
                    video._step(config, deadline)
                    if video.attempts:
                        video.write({'attempts': 0, 'next_attempt': False})
                    cr.commit()
                except (requests.RequestException, TransferError, UserError, ValueError, OSError, ShadowError) as exc:
                    cr.rollback()
                    video.invalidate_recordset()
                    if isinstance(exc, TransferError) and exc.reason in QUOTA:
                        video.write({'error': 'quota', 'next_attempt': self._quota_until()})
                        cr.commit()
                        break       # the next video would hit the same quota
                    retry = isinstance(exc, (requests.RequestException, ShadowError)) or (
                        isinstance(exc, TransferError) and exc.retry)
                    uncertain = isinstance(exc, TransferError) and exc.uncertain
                    attempts = video.attempts + 1
                    message = (str(exc) if isinstance(exc, (TransferError, UserError))
                               else 'Lỗi kết nối hoặc lưu file tạm (%s). Sẽ thử lại.' % type(exc).__name__)
                    vals = {'attempts': attempts, 'error': message[:250],
                            'next_attempt': fields.Datetime.now() + timedelta(minutes=min(2 ** attempts, 30))}
                    if video.state == 'done':
                        if not retry or attempts > 3:
                            vals['playlist_state'] = 'failed'
                    elif uncertain:
                        vals['state'] = 'uncertain'
                    elif not retry or attempts > 3:
                        vals['state'] = 'failed'
                    video.write(vals)
                    if vals.get('state') in ('failed', 'uncertain') and not video.sudo().upload_url:
                        video._cleanup()
                    cr.commit()
        finally:
            cr.execute('SELECT pg_advisory_unlock(%s, %s)', [LOCK, PUBLISH_LOCK])

    # ------------------------------------------------------------------ manager actions
    def _manager_lock(self):
        if not self.env.user.has_group('edu_gvnn.group_edu_manager'):
            raise AccessError('Chỉ quản lý GVNN được thay đổi video bài Speaking Test.')
        self.ensure_one()
        self.env.cr.execute('SELECT pg_try_advisory_xact_lock(%s, %s)', [LOCK, PUBLISH_LOCK])
        if not self.env.cr.fetchone()[0]:
            raise UserError('Đang gửi video lên YouTube. Hãy thử lại sau khoảng một phút.')
        self.invalidate_recordset()

    def action_retry(self):
        """A failed upload with a YouTube session resumes it. Anything else is cut again (the worker reuses a file it
        still has) and waits for *Đăng YouTube* once more."""
        self._manager_lock()
        if self.state == 'done' and self.playlist_state == 'failed':
            self.sudo().write({'playlist_state': 'pending', 'attempts': 0, 'next_attempt': False, 'error': False})
            return True
        if self.state != 'failed':
            raise UserError('Chỉ thử lại video đang báo lỗi.')
        if self.sudo().upload_url:
            self.sudo().write({'state': 'uploading', 'attempts': 0, 'next_attempt': False, 'error': False})
            return True
        job = self.session_id._test_split_job()
        if not job or not job._available():
            raise UserError('Bản xem trước đã hết hạn. Hãy tạo lại bản xem trước rồi bấm Cắt video.')
        self.sudo().write({'state': 'cutting', 'cut_sent': False, 'published_by': False, 'split_job_id': job.id,
                           'job_key': job.job_key, 'attempts': 0, 'next_attempt': False, 'error': False})
        return True

    def action_restart_checked(self):
        """Uncertain: the manager has checked the channel and found no video. A new upload session starts."""
        self._manager_lock()
        if self.state != 'uncertain':
            raise UserError('Chỉ đăng lại video đang cần kiểm tra YouTube.')
        self._cleanup()
        self.sudo().write({'state': 'queued', 'upload_url': False, 'channel_id': False, 'uploaded_bytes': 0,
                           'attempts': 0, 'next_attempt': False,
                           'error': False})
        return True

    def _open_cut(self, byte_range=None):
        """The worker's cut as an open stream for the manager to watch, or None when it is gone."""
        self.ensure_one()
        job = self.split_job_id
        if not job or job.job_key != self.job_key or not job._available():
            return None
        answer = self.env['edu.session.review.shadow'].sudo()._worker(
            'GET', '%s/cuts/%s' % (job._path(), self.cut_key), stream=True, timeout=(10, 300),
            headers={'Range': byte_range} if byte_range else {})
        if answer.status_code in (200, 206):
            return answer
        answer.close()
        if answer.status_code == 404:
            return None
        raise ShadowError('worker_http_%s' % answer.status_code)


def _minutes(seconds):
    total = int(round(seconds or 0))
    return '%d:%02d' % divmod(total, 60)


class SplitJobCuts(models.Model):
    _inherit = 'edu.session.split.job'

    def _request_cuts(self, videos):
        Shadow = self.env['edu.session.review.shadow'].sudo()
        body = {'cuts': [{'id': v.cut_key, 'start_part': v.start_part, 'start': v.start_seconds,
                          'end_part': v.end_part, 'end': v.end_seconds} for v in videos]}
        Shadow._job(Shadow._worker('POST', self._path() + '/cuts', json=body))

    def _poll_cuts(self, videos):
        Shadow = self.env['edu.session.review.shadow'].sudo()
        job = Shadow._job(Shadow._worker('GET', self._path()))
        if job.get('purged'):
            videos.write({'state': 'failed', 'error': 'expired'})
            return
        found = {row.get('id'): row for row in (job.get('result') or {}).get('cuts') or []}
        for video in videos:
            row = found.get(video.cut_key)
            if row and row.get('state') == 'done':
                video.write({'state': 'cut', 'error': False, 'cut_size': float(row.get('size') or 0),
                             'cut_duration': float(row.get('duration') or 0)})
            elif row and job['state'] == 'done':
                video.write({'state': 'failed', 'error': str(row.get('error') or 'cut_failed')[:120]})
            elif not row and job['state'] in ('done', 'failed', 'cancelled'):
                video.cut_sent = False      # the worker never got it (a lost answer): ask again


class SessionTestVideos(models.Model):
    _inherit = 'edu.session'

    test_video_ids = fields.One2many('edu.session.test.video', 'session_id', 'Video bài test',
                                     groups='edu_gvnn.group_edu_manager')
    test_playlist_id = fields.Char('Playlist bài test', readonly=True, copy=False, groups='edu_gvnn.group_edu_manager')
    test_playlist_title = fields.Char('Tên playlist bài test', readonly=True, copy=False,
                                      groups='edu_gvnn.group_edu_manager')
    test_playlist_url = fields.Char('Link playlist bài test', compute='_compute_test_playlist_url',
                                    compute_sudo=True, groups='edu_gvnn.group_edu_staff')

    @api.depends('test_playlist_id')
    def _compute_test_playlist_url(self):
        for session in self:
            session.test_playlist_url = (session.test_playlist_id and
                                         'https://www.youtube.com/playlist?list=' + session.test_playlist_id)

    def _test_segment_key(self, segment, signature=None):
        return cut_key(signature or segment.source_signature, segment.start_part, segment.start_seconds,
                       segment.end_part, segment.end_seconds)

    def _test_videos(self):
        return self.env['edu.session.test.video'].sudo().search([('session_id', '=', self.id)])

    def test_split_data(self):
        data = super().test_split_data()
        signature = self._review_signature()
        videos = {v.cut_key: v for v in self._test_videos()}
        segments = self.env['edu.session.test.segment'].sudo().browse([row['id'] for row in data['segments']])
        by_id = {s.id: s for s in segments}
        to_cut = to_publish = 0
        shown = set()
        for row in data['segments']:
            segment = by_id[row['id']]
            video = videos.get(self._test_segment_key(segment, signature))
            if video and video.student_id != segment.student_id:
                video = None        # the student changed since the cut: the old cut is not this segment's video
            row['video'] = video._editor_row() if video else False
            if video:
                shown.add(video.id)
            to_cut += not video or (video.state == 'failed' and not video.sudo().upload_url)
            to_publish += bool(video) and video.state == 'cut'
        config = self.env.ref('edu_video.config_default').sudo()
        others = [v for v in videos.values() if v.id not in shown and v.state in ('done', 'uploading', 'uncertain')]
        data['videos'] = {
            'to_cut': to_cut if data['preview']['available'] else 0,
            'to_publish': to_publish,
            'pending': any(v.state in ('cutting', 'queued', 'uploading') for v in videos.values()),
            'channel': config.channel_name or '',
            'privacy': dict(config._fields['privacy'].selection).get(config.privacy, ''),
            'playlist_url': self.sudo().test_playlist_url,
            'playlist_title': self.sudo().test_playlist_title or '',
            'others': [{'label': v._label(), 'status': v._status(), 'url': v.video_url or False} for v in others],
        }
        return data

    def test_split_save(self, segments):
        """Segments with a video on (or on its way to) YouTube must stay as they are; cuts of segments that are
        gone or changed are dropped (the worker forgets the file when the preview expires)."""
        self._check_test_split_access()
        signature = self._review_signature()
        wanted = {}
        for item in segments if isinstance(segments, list) else []:
            try:
                wanted[cut_key(signature, item['start_part'], item['start_seconds'], item['end_part'],
                               item['end_seconds'])] = int(item.get('student_id') or 0)
            except (KeyError, TypeError, ValueError, AttributeError):
                continue        # super() refuses the bad row with its own message
        videos = self._test_videos()
        for video in videos.filtered(lambda v: v._locked() and v.source_signature == signature):
            if wanted.get(video.cut_key) != video.student_id.id:
                raise ValidationError('Đoạn %s đã đăng hoặc đang đăng YouTube nên không sửa mốc, đổi học sinh hay '
                                      'xóa được.' % video._label())
        super().test_split_save(segments)
        kept = {self._test_segment_key(s, signature): s.student_id for s in self.sudo().test_segment_ids}
        videos.filtered(lambda v: not v._locked() and kept.get(v.cut_key) != v.student_id).unlink()
        return self.test_split_data()

    def test_split_cut(self):
        """Ask Kim Worker to cut every saved segment that has no video yet."""
        self._check_test_split_access()
        Shadow = self.env['edu.session.review.shadow'].sudo()
        Shadow._ready()
        if not self.env.ref('edu_review_shadow.cron_split_previews').sudo().active:
            raise UserError('Chức năng tách bài chưa được bật trên máy chủ này. Hãy nhờ quản trị viên kiểm tra.')
        job = self._test_split_job()
        if not job or not job._available():
            raise UserError('Cần bản xem trước còn hạn: Kim Worker cắt từ video gốc giữ cùng bản xem trước.')
        segments = self.sudo().test_segment_ids.sorted(lambda s: (s.start_part, s.start_seconds))
        if not segments:
            raise UserError('Hãy chia và lưu các đoạn trước khi cắt.')
        signature = self._review_signature()
        if segments.filtered(lambda s: s.source_signature != signature):
            raise UserError('Link Drive đã thay đổi sau khi lưu đoạn. Hãy kiểm tra lại mốc và lưu trước khi cắt.')
        # A segment without a student is cut and named Unknown; a student picked twice is still refused.
        named = segments.filtered('student_id')
        twice = [s.student_id.name for s in named if len(named.filtered(lambda o: o.student_id == s.student_id)) > 1]
        if twice:
            raise UserError('Học sinh %s có hơn một đoạn. Mỗi học sinh chỉ một video: xóa lượt thừa rồi lưu lại.'
                            % twice[0])
        Video = self.env['edu.session.test.video'].sudo()
        videos = {v.cut_key: v for v in self._test_videos()}
        new = Video
        for segment in segments:
            key = self._test_segment_key(segment, signature)
            video = videos.get(key)
            if video and video.student_id != segment.student_id and not video._locked():
                video.unlink()
                video = None
            if not video:
                new |= Video.create({'session_id': self.id, 'split_job_id': job.id, 'job_key': job.job_key,
                                     'student_id': segment.student_id.id, 'start_part': segment.start_part,
                                     'start_seconds': segment.start_seconds, 'end_part': segment.end_part,
                                     'end_seconds': segment.end_seconds, 'source_signature': signature,
                                     'cut_key': key, 'requested_by': self.env.uid})
            elif video.state == 'failed' and not video.upload_url:
                video.write({'state': 'cutting', 'cut_sent': False, 'error': False, 'split_job_id': job.id,
                             'job_key': job.job_key, 'published_by': False, 'attempts': 0, 'next_attempt': False})
                new |= video
        if not new:
            raise UserError('Mọi đoạn đã được cắt.')
        try:        # answer at once when the worker is free; otherwise the cron asks within a minute
            job._request_cuts(new)
            new.write({'cut_sent': True})
        except ShadowError as exc:
            _logger.info('test split %s: cut request left to the cron (%s)', self.id, exc.code)
        return self.test_split_data()

    def test_split_publish(self):
        """Queue every cut video of the current segments for YouTube (public, in the session's playlist)."""
        self._check_test_split_access()
        config = self.env.ref('edu_video.config_default').sudo()
        config._ready()
        if not config.playlist_authorized:
            raise UserError('Cần kết nối lại YouTube và cấp thêm quyền quản lý playlist.')
        if not config.processing_enabled:
            raise UserError('Xử lý video nền đang tắt trong cấu hình Google Video. Hãy nhờ quản trị viên kiểm tra.')
        if not self.env.ref('edu_review_shadow.cron_test_videos').sudo().active:
            raise UserError('Chức năng đăng video bài test chưa được bật trên máy chủ này. Hãy nhờ quản trị viên '
                            'kiểm tra.')
        signature = self._review_signature()
        current = {self._test_segment_key(s, signature): s.student_id for s in self.sudo().test_segment_ids}
        videos = self._test_videos().filtered(lambda v: v.state == 'cut' and current.get(v.cut_key) == v.student_id)
        if not videos:
            raise UserError('Không có video đã cắt đang chờ đăng.')
        for video in videos:
            video.write({'state': 'queued', 'title': video._youtube_title(), 'description': video._youtube_description(),
                         'published_by': self.env.uid, 'error': False, 'attempts': 0, 'next_attempt': False})
        return self.test_split_data()

    def test_split_video_action(self, video_id, action):
        self._check_test_split_access()
        video = self.env['edu.session.test.video'].sudo().browse(int(video_id)).exists()
        if not video or video.session_id != self:
            raise UserError('Không tìm thấy video của buổi này.')
        if action == 'retry':
            video.with_user(self.env.user).action_retry()
        elif action == 'restart':
            video.with_user(self.env.user).action_restart_checked()
        else:
            raise UserError('Thao tác không hợp lệ.')
        return self.test_split_data()

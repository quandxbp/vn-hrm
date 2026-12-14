import hashlib
import json
import logging
import math
import re
import shutil
import time
import uuid
from datetime import timedelta
from pathlib import Path
from urllib.parse import urlparse

import requests

from odoo import api, fields, models
from odoo.exceptions import AccessError, UserError
from odoo.tools import config as server_config

from .report import PROMPT, STUDENT_PROMPT, clock, generation_schema, validate_report

API = 'https://generativelanguage.googleapis.com'
CHUNK = 8 * 1024 * 1024
UPLOAD_CHUNK = 8 * 1024 * 1024
UPLOAD_GRANULARITY = 8 * 1024 * 1024
INFERENCE_TIMEOUT = 240
LOCK = 87425
_logger = logging.getLogger(__name__)
STAGE_LABELS = {'drive_metadata': 'đọc thông tin Drive', 'drive_download': 'tải video Drive',
    'upload_start': 'tạo phiên tải Gemini', 'upload_query': 'kiểm tra tiến độ tải Gemini',
    'upload_chunk': 'tải video lên Gemini', 'file_processing': 'Gemini xử lý video',
    'inference': 'chờ kết quả phân tích Gemini', 'validation': 'đọc và kiểm tra kết quả Gemini',
    'batch_submit': 'tạo tác vụ Gemini nền', 'batch_poll': 'kiểm tra kết quả Gemini nền',
    'cleanup': 'dọn file tạm Gemini'}
STATES = [('queued', 'Chờ phân tích'), ('processing', 'Đang xử lý video'),
          ('analyzing', 'Gemini đang phân tích'), ('done', 'Đã có nhận xét'),
          ('failed', 'Lỗi'), ('cancelled', 'Đã hủy')]


class ReviewError(Exception):
    def __init__(self, message, retry=False, uncertain=False, http_status=0):
        super().__init__(message)
        self.retry = retry
        self.http_status = http_status
        self.uncertain = uncertain


class ReviewWait(ReviewError):
    """A scheduling boundary, explicitly before sending an inference request."""

    def __init__(self, until):
        super().__init__('Chờ khung giờ phân tích ban đêm (giờ Việt Nam).')
        self.until = until


def transport_message(error, stage, uncertain=False):
    category = ('Hết thời gian chờ' if isinstance(error, requests.Timeout) else
                'Lỗi SSL' if isinstance(error, requests.exceptions.SSLError) else 'Mất kết nối')
    detail = STAGE_LABELS.get(stage, 'kết nối dịch vụ phân tích')
    return '%s ở bước %s. %s' % (category, detail,
        'Yêu cầu đã gửi nhưng chưa xác nhận kết quả; không tự gửi lại để tránh tính phí lặp.' if uncertain else
        'Tiến độ đã lưu; hệ thống sẽ thử lại trong giới hạn cho phép.')


def safe_upload_url(url):
    parsed = urlparse(url or '')
    try:
        valid = (parsed.scheme == 'https' and parsed.hostname == 'generativelanguage.googleapis.com'
                 and parsed.path.startswith('/upload/') and not parsed.username and not parsed.password
                 and parsed.port in (None, 443))
    except ValueError:
        valid = False
    if not valid:
        raise UserError('Gemini trả về địa chỉ upload không hợp lệ.')
    return url


def file_name(value):
    if not isinstance(value, str) or not re.fullmatch(r'files/[a-z0-9-]{1,80}', value):
        raise UserError('Gemini trả về mã file không hợp lệ.')
    return value


class SessionReview(models.Model):
    _name = 'edu.session.review'
    _description = 'Nhận xét AI buổi học'
    _order = 'id desc'
    _rec_name = 'name'

    name = fields.Char('Báo cáo', default='Nhận xét AI', required=True)
    session_id = fields.Many2one('edu.session', 'Buổi học', required=True, ondelete='restrict', index=True)
    source_signature = fields.Char(index=True)
    model_name = fields.Char('Model sử dụng', required=True)
    execution_mode = fields.Selection([('sync', 'Trực tiếp'), ('batch', 'Xử lý nền (Batch)')],
        default='sync', required=True, readonly=True, copy=False)
    batch_name = fields.Char('Mã tác vụ Gemini', readonly=True, copy=False)
    batch_token = fields.Char(readonly=True, copy=False, groups='base.group_no_one')
    batch_submitted_at = fields.Datetime('Gửi tác vụ nền lúc', readonly=True, copy=False)
    batch_status = fields.Char('Trạng thái tác vụ nền', readonly=True, copy=False)
    batch_response = fields.Json(readonly=True, copy=False, groups='base.group_no_one')
    batch_cleaned = fields.Boolean(copy=False)
    can_retry_batch_submission = fields.Boolean(compute='_compute_can_retry_batch_submission')
    prompt_version = fields.Char('Phiên bản tiêu chí', default='2.1', readonly=True)
    roster_snapshot = fields.Json('Danh sách học sinh lúc yêu cầu', readonly=True, default=lambda self: [])
    planned_minutes = fields.Float('Thời lượng theo lịch (phút)', readonly=True)
    student_report = fields.Text('Tham gia và cảnh báo học sinh', readonly=True)
    student_alert_count = fields.Integer('Số học sinh có cảnh báo', readonly=True)
    student_report_available = fields.Boolean('Có báo cáo học sinh', readonly=True)
    state = fields.Selection(STATES, string='Trạng thái', default='queued', required=True, index=True)
    requested_by = fields.Many2one('res.users', 'Người yêu cầu', default=lambda self: self.env.user, readonly=True)
    part_ids = fields.One2many('edu.session.review.part', 'review_id')
    finished_at = fields.Datetime('Hoàn tất lúc', readonly=True)
    error = fields.Text('Lỗi phân tích', readonly=True)
    last_stage = fields.Selection(list(STAGE_LABELS.items()), 'Bước xử lý gần nhất', readonly=True)
    last_error_type = fields.Char('Loại lỗi kỹ thuật', readonly=True)
    last_error_stage = fields.Selection(list(STAGE_LABELS.items()), 'Bước phát sinh lỗi', readonly=True)
    provider_response = fields.Json('Phản hồi Gemini gốc', readonly=True, copy=False, groups='base.group_no_one')
    attempts = fields.Integer(readonly=True)
    next_attempt = fields.Datetime(readonly=True)
    analysis_started = fields.Boolean(copy=False)
    lesson_review_done = fields.Boolean(related='session_id.ai_review_done')
    cleanup_pending = fields.Boolean('Chờ dọn dữ liệu tạm', default=False, copy=False)
    summary = fields.Text('Nhận xét tổng quát', readonly=True)
    sufficient_data = fields.Boolean('Đủ dữ liệu ước lượng thời gian', readonly=True)
    quality_note = fields.Text('Chất lượng bản ghi / giới hạn', readonly=True)
    total_minutes = fields.Float('Tổng thời lượng video (phút)', readonly=True, digits=(12, 2))
    teaching_minutes = fields.Float('Dạy/học thực tế ước lượng (phút)', readonly=True, digits=(12, 2))
    teaching_percent = fields.Float('Tỷ lệ hoạt động dạy/học ước lượng (%)', readonly=True, digits=(12, 1))
    interaction_level = fields.Selection([
        ('low', 'Thấp'), ('medium', 'Trung bình'), ('good', 'Tốt'),
        ('insufficient', 'Chưa đủ dữ liệu')], string='Mức độ tương tác', readonly=True)
    interaction_comment = fields.Text('Nhận xét tương tác', readonly=True)
    strengths = fields.Text('Điểm mạnh và dẫn chứng', readonly=True)
    improvements = fields.Text('Điểm cần cải thiện và dẫn chứng', readonly=True)
    lesson_content = fields.Text('Nội dung đã dạy', readonly=True)
    timing_note = fields.Text('Căn cứ xác định thời gian', readonly=True)
    teaching_started_at = fields.Char('Bắt đầu giảng dạy', readonly=True)
    timing_details = fields.Text('Các khoảng giảng dạy', readonly=True)
    score_available = fields.Boolean('Có điểm đánh giá', readonly=True)
    score_total = fields.Float('Điểm chất lượng / 10', readonly=True, digits=(4, 1))
    score_content = fields.Float('Nội dung / 2,5', readonly=True, digits=(3, 1))
    score_instruction = fields.Float('Hướng dẫn / 2,5', readonly=True, digits=(3, 1))
    score_interaction = fields.Float('Tương tác / 2,5', readonly=True, digits=(3, 1))
    score_management = fields.Float('Tổ chức / 2,5', readonly=True, digits=(3, 1))
    score_details = fields.Text('Căn cứ chấm điểm', readonly=True)
    score_display = fields.Char(compute='_compute_report_display')
    time_display = fields.Char(compute='_compute_report_display')
    ratio_display = fields.Char(compute='_compute_report_display')
    result_json = fields.Json(readonly=True)
    source_current = fields.Boolean('Khớp dữ liệu buổi học hiện tại', compute='_compute_source_current')

    @api.depends('score_available', 'score_total', 'sufficient_data', 'teaching_minutes', 'total_minutes',
                 'teaching_percent', 'state')
    def _compute_report_display(self):
        for review in self:
            review.score_display = ('%.1f / 10' % review.score_total) if review.score_available else 'Chưa có điểm'
            review.time_display = ('%s / %s' % (clock(review.teaching_minutes * 60), clock(review.total_minutes * 60))) \
                if review.sufficient_data else 'Chưa đủ dữ liệu'
            review.ratio_display = ('%.1f%% thời lượng video' % review.teaching_percent) \
                if review.sufficient_data else 'Chưa thể ước lượng'

    def action_reanalyze(self):
        self.ensure_one()
        self._manager()
        return self.session_id.action_analyze_lesson()

    @api.depends('session_id.google_drive_url', 'session_id.recording_part_ids.google_drive_url', 'source_signature',
                 'session_id.attendee_ids.student_id', 'session_id.attendee_ids.student_id.name_en',
                 'session_id.attendee_ids.student_id.name_vi', 'session_id.time_start', 'session_id.time_end',
                 'roster_snapshot', 'planned_minutes', 'prompt_version')
    def _compute_source_current(self):
        for review in self:
            review.source_current = review.source_signature == review.session_id._review_signature()
            if review.prompt_version == '2.1':
                review.source_current = review.source_current and (review.roster_snapshot or []) == review.session_id._review_roster() \
                    and abs(review.planned_minutes - max(0, (review.session_id.time_end - review.session_id.time_start) * 60)) < 0.001

    @api.depends('state', 'execution_mode', 'analysis_started', 'batch_name', 'create_date',
                 'batch_submitted_at', 'source_current', 'part_ids.state')
    def _compute_can_retry_batch_submission(self):
        for review in self:
            review.can_retry_batch_submission = bool(
                review.state == 'failed' and review.execution_mode == 'batch'
                and not review.analysis_started and not review.batch_name and not review._expired()
                and review.source_current and review.part_ids
                and not review.part_ids.filtered(lambda item: item.state != 'ready'))

    def _manager(self):
        if not self.env.user.has_group('edu_gvnn.group_edu_manager'):
            raise AccessError('Chỉ quản lý GVNN được phân tích hoặc hủy nhận xét AI.')
        self.check_access_rights('read')
        self.check_access_rule('read')

    def _config(self):
        return self.env.ref('edu_video.config_default').sudo()

    def _checkpoint(self):
        # Called only by the background worker; tests replace this method.
        self.env.cr.commit()

    def _gemini(self, method, path, **kwargs):
        headers = dict(kwargs.pop('extra_headers', {}))
        headers['x-goog-api-key'] = self._config().review_api_key
        timeout = kwargs.pop('request_timeout', (10, 45))
        command = headers.get('X-Goog-Upload-Command', '')
        stage = ('batch_submit' if path.endswith(':batchGenerateContent') else
                 'batch_poll' if method == 'GET' and path.startswith('/v1beta/batches') else
                 'inference' if path.endswith(':generateContent') else
                 'upload_query' if command == 'query' else
                 'upload_chunk' if command.startswith('upload') else
                 'upload_start' if command == 'start' else
                 'cleanup' if method == 'DELETE' else 'file_processing')
        self.last_stage = stage
        try:
            response = requests.request(method, API + path, headers=headers,
                timeout=timeout, allow_redirects=False, **kwargs)
        except requests.RequestException as exc:
            self.last_error_type = type(exc).__name__
            _logger.warning('AI review %s transport failure stage=%s type=%s', self.id, stage, type(exc).__name__)
            uncertain = stage in ('inference', 'batch_submit')
            raise ReviewError(transport_message(exc, stage, uncertain=uncertain),
                              retry=True, uncertain=uncertain) from exc
        if response.status_code == 404 and (method == 'DELETE' or
                method == 'POST' and path.startswith('/v1beta/batches/') and path.endswith(':cancel')):
            return response
        if not 200 <= response.status_code < 300:
            status = response.status_code
            self.last_error_type = 'HTTP_%s' % status
            provider_error = {}
            try:
                provider_error = (response.json() or {}).get('error') or {}
            except (ValueError, TypeError, AttributeError):
                pass
            provider_status = provider_error.get('status') if isinstance(provider_error, dict) else False
            if stage == 'batch_submit':
                # Keep only Google's structured status, never request data, URLs or credentials.
                self.batch_status = provider_status or 'HTTP_%s' % status
                self.batch_response = {'error': {
                    'code': status,
                    'status': provider_status or '',
                }}
            from .retry_policy import retry_seconds, daily_quota
            delay = retry_seconds(response.headers, provider_error, fields.Datetime.now())
            self._record_retry_metadata(status, delay, daily_quota(provider_error))
            response.close()
            message = ('Project của API key chưa đáp ứng điều kiện chạy Gemini Batch '
                       '(FAILED_PRECONDITION). Batch chỉ khả dụng ở Paid Tier; hãy bật Billing cho đúng project, '
                       'sau đó bấm “Gửi lại tác vụ nền”. Video đã tải lên được giữ tạm để không phải gửi lại.'
                       if stage == 'batch_submit' and status == 400 and provider_status == 'FAILED_PRECONDITION' else
                       'Gemini tạm quá tải hoặc dịch vụ chưa sẵn sàng (HTTP %s). Hệ thống sẽ chờ rồi thử lại trong giới hạn cho phép.' % status
                       if status in (500, 502, 503, 504) else
                       'Gemini giới hạn tần suất hoặc hạn mức (HTTP 429). Hệ thống sẽ chờ theo thời gian Google yêu cầu.'
                       if status == 429 else
                       'Gemini từ chối dữ liệu tải video (HTTP %s). Kiểm tra phiên tải, kích thước phần và offset.' % status
                       if stage in ('upload_chunk', 'upload_query', 'upload_start') and status == 400 else
                       'Gemini HTTP %s. Kiểm tra API key, model, hạn mức và quyền dự án.' % status)
            raise ReviewError(message,
                              retry=status in (429, 500, 502, 503, 504), http_status=status)
        return response

    def _record_retry_metadata(self, status, delay, daily):
        """Extension hook; no response contents or credentials are retained."""

    def _retry_schedule(self, exc, attempts, retry):
        return retry, fields.Datetime.now() + timedelta(minutes=2 ** attempts) if retry else False

    def _durations(self):
        return {part.number: part.duration for part in self.part_ids}

    def _apply_result(self, response):
        self.last_stage = 'validation'
        self.provider_response = response
        candidates = response.get('candidates') or []
        if len(candidates) != 1 or candidates[0].get('finishReason') != 'STOP':
            raise UserError('Gemini chưa trả đủ nhận xét hoặc đã dừng vì giới hạn nội dung. Hãy kiểm tra rồi phân tích lại.')
        content = candidates[0].get('content', {}).get('parts', [])
        text = ''.join(item.get('text', '') for item in content if not item.get('thought'))
        try:
            data = json.loads(text)
        except (ValueError, TypeError) as exc:
            raise UserError('Gemini trả về JSON chưa hợp lệ. Phản hồi đã được giữ lại; không tự gửi lại yêu cầu phân tích.') from exc
        # Keep the response for diagnosis/revalidation without another paid request.
        # This field has the same manager-only ACL as the rest of the review.
        self.result_json = data
        values = validate_report(data, self._durations(), require_v2=self.prompt_version in ('2.0', '2.1'),
            require_students=self.prompt_version == '2.1', roster=self.roster_snapshot,
            planned_minutes=self.planned_minutes)
        self.write(dict(values, state='done', result_json=data, finished_at=fields.Datetime.now(),
                        error=False, last_error_type=False, last_error_stage=False, cleanup_pending=True))

    def _step(self):
        self.ensure_one()
        self.session_id._check_week_unlocked()
        config = self._config()
        config._review_ready()
        if self.source_signature != self.session_id._review_signature():
            raise UserError('Các link Drive đã thay đổi. Hãy phân tích lại các video hiện tại.')
        if self.session_id.state == 'cancel':
            raise UserError('Buổi học đã nghỉ; không tiếp tục gửi video để phân tích.')
        unknown = self.part_ids.filtered(lambda item: item._needs_metadata())[:1]
        if unknown:
            # Check the whole lesson's size before downloading/uploading any part.
            unknown._metadata()
            return True
        part = self.part_ids.filtered(lambda item: item.state != 'ready')[:1]
        if part:
            self.state = 'processing'
            return part._step()
        if sum(self.part_ids.mapped('duration')) > config.review_max_minutes * 60:
            raise UserError('Tổng thời lượng vượt giới hạn phân tích đã cấu hình.')
        if self.state != 'analyzing':
            # Start the inference in a fresh cron invocation, leaving time for its response.
            self.state = 'analyzing'
            return False
        if self.execution_mode == 'batch':
            return self._batch_step()
        if self.analysis_started:
            raise UserError('Yêu cầu Gemini trước chưa được xác nhận. Hãy tạo lần phân tích mới để tránh gửi lặp tự động.')
        if not self._prepare_inference_sources():
            return True
        self.analysis_started = True
        self._checkpoint()
        try:
            with self._gemini('POST', '/v1beta/models/' + self.model_name + ':generateContent',
                              json=self._analysis_payload(), request_timeout=(10, INFERENCE_TIMEOUT)) as response:
                result = response.json()
        except ReviewError as exc:
            # An explicit rejected HTTP request is safe to retry; a lost response is not.
            if not exc.uncertain:
                self.analysis_started = False
            raise
        self._apply_result(result)
        return True

    def _prepare_inference_sources(self):
        """Validate source accessibility before recording inference intent."""
        return True

    def _analysis_payload(self):
        parts = [{'text': PROMPT}]
        if self.prompt_version == '2.1':
            parts.extend([{'text': STUDENT_PROMPT}, {'text': 'Danh sách đối chiếu (dữ liệu): ' + json.dumps(
                {'students': self.roster_snapshot or [], 'scheduled_minutes': self.planned_minutes}, ensure_ascii=False)}])
        for item in self.part_ids.sorted('number'):
            parts.extend([
                {'text': 'Phần %s; thời lượng %s (%.3f giây). start/end dùng chuỗi MM:SS từ 00:00, '
                         'không vượt thời lượng này.' % (item.number, clock(math.floor(item.duration)), item.duration)},
                {'fileData': item._analysis_file_data()},
            ])
        generation = {
            'temperature': 0.2, 'maxOutputTokens': 8192,
            'responseMimeType': 'application/json', 'responseJsonSchema': generation_schema(include_students=self.prompt_version == '2.1'),
        }
        if self.model_name.startswith('gemini-3'):
            generation['thinkingConfig'] = {'thinkingLevel': 'low'}
        return {'contents': [{'role': 'user', 'parts': parts}], 'generationConfig': generation}

    def _expired(self):
        if self.execution_mode == 'batch' and self.batch_submitted_at:
            return self.batch_submitted_at < fields.Datetime.now() - timedelta(hours=36)
        return self.create_date < fields.Datetime.now() - timedelta(hours=24)

    @staticmethod
    def _safe_batch_name(value):
        if not isinstance(value, str) or not re.fullmatch(r'batches/[A-Za-z0-9_-]{1,200}', value):
            raise UserError('Gemini trả mã tác vụ nền không hợp lệ.')
        return value

    def _find_batch(self):
        """Recover an acknowledged-or-uncertain create using its checkpointed UUID.

        Never repost when a list request fails or when the job is not yet visible.
        """
        token = None
        for _ in range(20):
            with self._gemini('GET', '/v1beta/batches', params={
                    'pageSize': 100, **({'pageToken': token} if token else {})}) as response:
                page = response.json()
            matches = [item for item in page.get('operations', [])
                       if item.get('metadata', {}).get('displayName') == self.batch_token]
            if len(matches) > 1:
                raise UserError('Có nhiều tác vụ Gemini cùng mã đối chiếu; cần quản lý kiểm tra.')
            if matches:
                job = matches[0]
                model = job.get('metadata', {}).get('model')
                if model and model != 'models/' + self.model_name:
                    raise UserError('Tác vụ nền không khớp model đã yêu cầu.')
                self.batch_name = self._safe_batch_name(job.get('name'))
                self._checkpoint()
                return
            token = page.get('nextPageToken')
            if not token:
                return
        raise ReviewError('Chưa dò hết danh sách tác vụ Gemini; chưa gửi thêm yêu cầu.', retry=True)

    def _batch_step(self):
        if not self.batch_name and self.analysis_started:
            if not self.batch_token:
                raise UserError('Yêu cầu cũ thiếu mã đối chiếu; không tự gửi lại để tránh tính phí trùng.')
            self._find_batch()
            if not self.batch_name:
                self.batch_status = 'Đang đối chiếu yêu cầu đã gửi'
                self.next_attempt = fields.Datetime.now() + timedelta(minutes=2)
                return False
        if not self.batch_name:
            self.write({'batch_token': 'kim-review-' + uuid.uuid4().hex,
                        'analysis_started': True, 'batch_submitted_at': fields.Datetime.now()})
            self._checkpoint()  # durable intent BEFORE the potentially billable POST
            payload = {'batch': {'displayName': self.batch_token, 'inputConfig': {'requests': {
                'requests': [{'request': dict(self._analysis_payload(), model='models/' + self.model_name),
                              'metadata': {'key': self.batch_token}}]}}}}
            try:
                with self._gemini('POST', '/v1beta/models/' + self.model_name + ':batchGenerateContent',
                                  json=payload) as response:
                    job = response.json()
            except ReviewError:
                # Explicit client rejection: no job was accepted. Ambiguous 5xx/network
                # failures keep the intent; the next attempt only lists/polls jobs.
                if self.last_error_type in ('HTTP_400', 'HTTP_401', 'HTTP_403', 'HTTP_404', 'HTTP_429'):
                    self.write({'analysis_started': False, 'batch_token': False, 'batch_submitted_at': False})
                raise
            self.batch_name = self._safe_batch_name(job.get('name'))
            self._checkpoint()
        else:
            with self._gemini('GET', '/v1beta/' + self._safe_batch_name(self.batch_name)) as response:
                job = response.json()
        if job.get('name') != self.batch_name:
            raise UserError('Kết quả không khớp mã tác vụ Gemini đã lưu.')
        self.batch_status = job.get('metadata', {}).get('state', '')
        if not job.get('done'):
            self.next_attempt = fields.Datetime.now() + timedelta(minutes=1)
            return False
        self.batch_response = job  # retained privately even if validation rejects it
        self._checkpoint()
        if job.get('error'):
            raise UserError('Tác vụ Gemini nền đã dừng lỗi (mã %s). Kết quả được giữ để kiểm tra.' %
                            job['error'].get('code', 'unknown'))
        rows = job.get('response', {}).get('inlinedResponses', {}).get('inlinedResponses', [])
        if len(rows) != 1:
            raise UserError('Gemini chưa trả đúng một kết quả inline; không tự tạo tác vụ mới.')
        row = rows[0]
        if row.get('metadata', {}).get('key', self.batch_token) != self.batch_token:
            raise UserError('Kết quả Gemini không khớp mã báo cáo yêu cầu.')
        if row.get('error') or not row.get('response'):
            raise UserError('Yêu cầu trong tác vụ Gemini nền bị từ chối; xem phản hồi đã lưu.')
        self._apply_result(row['response'])
        return True

    def action_resume_batch(self):
        """Retry only retrieval, never create a new paid analysis."""
        self._manager()
        for review in self:
            self.env.cr.execute('SELECT pg_try_advisory_xact_lock(%s, %s)', [LOCK, review.id])
            if not self.env.cr.fetchone()[0]:
                raise UserError('Tác vụ đang xử lý, hãy thử lại sau.')
            if review.state != 'failed' or review.execution_mode != 'batch' or not review.analysis_started \
                    or not review.batch_token or review.batch_cleaned:
                raise UserError('Báo cáo này không có tác vụ nền còn giữ để lấy kết quả.')
            review.sudo().write({'state': 'analyzing', 'attempts': 0, 'next_attempt': False,
                                'error': False, 'cleanup_pending': False})

    def action_retry_batch_submission(self):
        """Retry a create that Gemini explicitly rejected, without making a new review."""
        self._manager()
        for review in self:
            if review.lesson_review_done:
                raise UserError('Buổi học đã có nhận xét AI thành công.')
            self.env.cr.execute('SELECT pg_try_advisory_xact_lock(%s, %s)', [LOCK, review.id])
            if not self.env.cr.fetchone()[0]:
                raise UserError('Tác vụ đang xử lý, hãy thử lại sau.')
            if review.state != 'failed' or review.execution_mode != 'batch' or review.analysis_started \
                    or review.batch_name or review._expired():
                raise UserError('Báo cáo này không thể gửi lại tác vụ nền an toàn.')
            if not review.source_current:
                raise UserError('Video hoặc danh sách học sinh đã thay đổi. Hãy tạo lần phân tích mới.')
            if not review.part_ids or review.part_ids.filtered(lambda item: item.state != 'ready'):
                raise UserError('File video tạm không còn sẵn sàng; hãy tạo lần phân tích mới.')
            review.sudo().write({'state': 'analyzing', 'attempts': 0, 'next_attempt': False,
                                'error': False, 'last_error_type': False, 'last_error_stage': False,
                                'batch_status': False, 'batch_response': False, 'cleanup_pending': False})

    def _cleanup(self):
        """Delete only this review's temporary files. Never touch the upload cache."""
        complete = True
        # A retrieval/network failure does not mean the paid server job failed.
        # Keep its sources until a manager resumes retrieval or the job expires.
        if self.execution_mode == 'batch' and self.state == 'failed' and not self._expired() and (
                (self.analysis_started and not self.batch_response) or
                (not self.analysis_started and not self.batch_name and not self.result_json
                 and self.part_ids and not self.part_ids.filtered(lambda item: item.state != 'ready'))):
            self.cleanup_pending = True
            return
        if self.execution_mode == 'batch' and self.analysis_started and self.batch_token and not self.batch_cleaned:
            try:
                if not self.batch_name:
                    self._find_batch()
                    if not self.batch_name and not self._expired():
                        self.cleanup_pending = True
                        return
                if self.batch_name:
                    path = '/v1beta/' + self._safe_batch_name(self.batch_name)
                    # Cancellation is asynchronous; keep sources until confirmed.
                    if self.state != 'done' and self.batch_status not in (
                            'JOB_STATE_SUCCEEDED', 'JOB_STATE_FAILED', 'JOB_STATE_CANCELLED', 'JOB_STATE_EXPIRED'):
                        with self._gemini('POST', path + ':cancel', json={}) as cancellation:
                            absent = cancellation.status_code == 404
                        if not absent:
                            with self._gemini('GET', path) as response:
                                job = response.json()
                            if not job.get('done'):
                                self.cleanup_pending = True
                                return
                            self.batch_status = job.get('metadata', {}).get('state', '')
                    with self._gemini('DELETE', path):
                        pass
                self.batch_cleaned = True
            except (ReviewError, requests.RequestException, UserError):
                self.cleanup_pending = True
                return
        for part in self.part_ids:
            part._remove_local()
        for part in self.part_ids:
            if part.gemini_name:
                try:
                    with self._gemini('DELETE', '/v1beta/' + file_name(part.gemini_name)):
                        pass
                    part.gemini_name = False
                except (ReviewError, requests.RequestException, UserError):
                    complete = False
                    break
        self.cleanup_pending = not complete

    def action_cancel(self):
        self._manager()
        for review in self:
            self.env.cr.execute('SELECT pg_try_advisory_xact_lock(%s, %s)', [LOCK, review.id])
            if not self.env.cr.fetchone()[0]:
                raise UserError('Tác vụ đang xử lý. Hãy thử hủy sau ít phút.')
            if review.state not in ('done', 'cancelled'):
                review.sudo().write({'state': 'cancelled', 'cleanup_pending': True})

    @api.model
    def _due_review_domain(self):
        return [('state', 'in', ['queued', 'processing', 'analyzing']),
                '|', ('session_id.ai_review_done', '=', False),
                '&', '&', '&', '&', ('analysis_started', '=', False), ('batch_name', '=', False),
                ('batch_token', '=', False), ('provider_response', '=', False), ('result_json', '=', False),
                '|', ('session_id.week_id', '=', False), ('session_id.week_id.is_locked', '=', False),
                '|', ('next_attempt', '=', False), ('next_attempt', '<=', fields.Datetime.now())]

    @api.model
    def _next_due_review(self):
        return self.sudo().search(self._due_review_domain(), order='id', limit=1)

    @api.model
    def _cron_process(self):
        config = self.env.ref('edu_video.config_default').sudo()
        # A clone/neutralized DB must never send data, even if a copied key exists.
        neutralized = self.env['ir.config_parameter'].sudo().get_param('database.is_neutralized')
        if str(neutralized).lower() in ('true', '1', 'yes') or not config.review_enabled or not config.review_api_key:
            return
        self.env.cr.execute('SELECT pg_try_advisory_lock(%s, 0)', [LOCK])
        if not self.env.cr.fetchone()[0]:
            return
        try:
            cleanup = self.sudo().search([('cleanup_pending', '=', True),
                ('state', 'in', ['done', 'failed', 'cancelled']),
                '|', ('next_attempt', '=', False), ('next_attempt', '<=', fields.Datetime.now())], limit=1)
            if cleanup:
                try:
                    cleanup._cleanup()
                except OSError:
                    cleanup.cleanup_pending = True
                cleanup.next_attempt = fields.Datetime.now() + timedelta(hours=1)
                cleanup._checkpoint()
            review = self._next_due_review()
            if not review:
                return
            self.env.cr.execute('SELECT pg_try_advisory_lock(%s, %s)', [LOCK, review.id])
            if not self.env.cr.fetchone()[0]:
                return
            try:
                deadline = time.monotonic() + 35
                while time.monotonic() < deadline:
                    review.invalidate_recordset()
                    config.invalidate_recordset()
                    if review.state not in ('queued', 'processing', 'analyzing') or not config.review_enabled:
                        break
                    try:
                        review.session_id._check_week_unlocked()
                    except UserError:
                        break  # Do not fail/retry or reset an existing provider receipt.
                    if review.lesson_review_done:
                        if not (review.analysis_started or review.batch_name or review.batch_token
                                or review.provider_response or review.result_json):
                            review.write({'state': 'cancelled', 'cleanup_pending': True,
                                          'immediate_until': False})
                            review._checkpoint()
                        break
                    if review._expired():
                        raise UserError('Tác vụ phân tích quá hạn. Hãy kiểm tra kết quả trên Gemini trước khi phân tích lại.')
                    progressed = review._step()
                    # A scheduler yield is not successful work and must not erase
                    # failure counters/receipts (or retries could run forever).
                    if not review.wait_reason:
                        review.write(dict({'attempts': 0, 'error': False}, **({'next_attempt': False} if progressed else {})))
                    review._checkpoint()
                    if review.state == 'done' or not progressed:
                        break
            except ReviewWait as exc:
                review.write({'wait_reason': str(exc), 'next_attempt': exc.until})
                review._checkpoint()
            except (ReviewError, requests.RequestException, UserError, ValueError, KeyError, TypeError, OSError) as exc:
                retry = (isinstance(exc, requests.RequestException) or isinstance(exc, ReviewError) and exc.retry)
                # An unconfirmed analysis POST can incur cost: do not repeat it automatically.
                retry = retry and (not review.analysis_started or
                    review.execution_mode == 'batch' and bool(review.batch_token))
                attempts = review.attempts + 1
                retry = retry and attempts <= 3
                retry, retry_at = review._retry_schedule(exc, attempts, retry)
                kind = type(exc).__name__
                stage = review.last_stage or ('inference' if review.analysis_started else 'file_processing')
                _logger.warning('AI review %s failed stage=%s type=%s retry=%s', review.id, stage, kind, retry)
                message = (str(exc) if isinstance(exc, (ReviewError, UserError)) else
                    transport_message(exc, stage, uncertain=review.analysis_started) if isinstance(exc, requests.RequestException) else
                    'Lỗi dữ liệu ở bước %s (%s). Tiến độ và phản hồi đã được giữ để kiểm tra.' % (STAGE_LABELS.get(stage, stage), kind))
                review.write({'state': review.state if retry else 'failed', 'attempts': attempts,
                    'last_error_stage': stage,
                    'last_error_type': review.last_error_type if isinstance(exc, ReviewError) and review.last_error_type else kind,
                    'error': message, 'cleanup_pending': not retry,
                    'next_attempt': retry_at if retry else False})
                review._checkpoint()
            finally:
                self.env.cr.execute('SELECT pg_advisory_unlock(%s, %s)', [LOCK, review.id])
        finally:
            self.env.cr.execute('SELECT pg_advisory_unlock(%s, 0)', [LOCK])

    @api.model
    def _cron_cleanup(self):
        deadline = time.monotonic() + 35
        expired = fields.Datetime.now() - timedelta(hours=24)
        reviews = self.sudo().search(['|', ('next_attempt', '=', False), ('next_attempt', '<=', fields.Datetime.now()),
            '|', ('cleanup_pending', '=', True), '&', ('state', 'in', ['queued', 'processing', 'analyzing']),
            '|', '&', ('batch_submitted_at', '=', False), ('create_date', '<', expired),
            ('batch_submitted_at', '<', fields.Datetime.now() - timedelta(hours=36))], limit=20)
        for review in reviews:
            if time.monotonic() > deadline:
                break
            self.env.cr.execute('SELECT pg_try_advisory_xact_lock(%s, %s)', [LOCK, review.id])
            if not self.env.cr.fetchone()[0]:
                continue
            if review.state in ('queued', 'processing', 'analyzing'):
                if not review._expired():
                    continue
                review.write({'state': 'failed', 'error': 'Tác vụ quá 24 giờ; hãy phân tích lại.', 'cleanup_pending': True})
            if review._config().review_api_key:
                try:
                    review._cleanup()
                except OSError:
                    pass
                if review.cleanup_pending:
                    review.next_attempt = fields.Datetime.now() + timedelta(hours=1)
            else:
                for part in review.part_ids:
                    try:
                        part._remove_local()
                    except OSError:
                        pass


class ReviewPart(models.Model):
    _name = 'edu.session.review.part'
    _description = 'Video nguồn của nhận xét AI'
    _order = 'number'

    review_id = fields.Many2one('edu.session.review', required=True, ondelete='cascade')
    number = fields.Integer('Phần', required=True)
    source_url = fields.Char('Link Drive', required=True)
    file_id = fields.Char(required=True, groups='base.group_no_one')
    resource_key = fields.Char(groups='base.group_no_one')
    state = fields.Selection([('download', 'Tải Drive'), ('upload', 'Gửi Gemini'),
        ('waiting', 'Gemini xử lý'), ('ready', 'Sẵn sàng')], string='Trạng thái', default='download', required=True)
    total_bytes = fields.Float(digits=(20, 0))
    mime_type = fields.Char()
    checksum = fields.Char(groups='base.group_no_one')
    upload_url = fields.Char(groups='base.group_no_one', copy=False)
    upload_granularity = fields.Integer(default=UPLOAD_GRANULARITY, readonly=True, copy=False)
    uploaded_bytes = fields.Float('Gemini đã nhận (byte)', digits=(20, 0), readonly=True, copy=False)
    upload_percent = fields.Float('Tải lên Gemini (%)', compute='_compute_upload_percent')
    gemini_name = fields.Char(groups='base.group_no_one', copy=False)
    gemini_uri = fields.Char(groups='base.group_no_one', copy=False)
    duration = fields.Float('Thời lượng (giây)', digits=(16, 3))

    @api.depends('state', 'uploaded_bytes', 'total_bytes')
    def _compute_upload_percent(self):
        for part in self:
            part.upload_percent = (100 if part.state in ('waiting', 'ready') else
                min(100, 100 * part.uploaded_bytes / part.total_bytes) if part.total_bytes else 0)

    def _path(self):
        self.ensure_one()
        root = Path(server_config['data_dir']) / 'edu_session_review'
        uuid = self.env['ir.config_parameter'].sudo().get_param('database.uuid', '')
        digest = hashlib.sha256((self.env.cr.dbname + uuid).encode()).hexdigest()[:24]
        folder = root / digest
        if root.is_symlink() or folder.is_symlink():
            raise UserError('Thư mục tạm nhận xét AI không hợp lệ.')
        folder.mkdir(mode=0o700, parents=True, exist_ok=True)
        path = folder / ('%s.video' % self.id)
        if path.is_symlink():
            raise UserError('File tạm nhận xét AI không hợp lệ.')
        return path

    def _needs_metadata(self):
        self.ensure_one()
        return not self.total_bytes

    def _analysis_file_data(self):
        self.ensure_one()
        return {'fileUri': self.gemini_uri, 'mimeType': self.mime_type}

    def _remove_local(self):
        self._path().unlink(missing_ok=True)

    def _drive(self, **kwargs):
        config = self.review_id._config()
        headers = kwargs.pop('headers', {})
        if self.resource_key:
            headers['X-Goog-Drive-Resource-Keys'] = '%s/%s' % (self.file_id, self.resource_key)
        for attempt in range(2):
            headers['Authorization'] = 'Bearer ' + config._token('drive', force=bool(attempt))
            response = requests.get('https://www.googleapis.com/drive/v3/files/' + self.file_id,
                headers=headers, timeout=(10, 45), allow_redirects=False, **kwargs)
            if response.status_code != 401:
                break
            response.close()
        if response.status_code not in (200, 206):
            status = response.status_code
            response.close()
            self.review_id.last_error_type = 'HTTP_%s' % status
            raise ReviewError('Không tải được video Drive (HTTP %s).' % status, status in (429, 500, 502, 503))
        return response

    def _metadata(self):
        self.review_id.last_stage = 'drive_metadata'
        with self._drive(params={'fields': 'size,mimeType,md5Checksum,capabilities(canDownload)',
                                 'supportsAllDrives': 'true'}) as response:
            info = response.json()
        size = int(info.get('size', 0))
        config = self.review_id._config()
        total = sum((self.review_id.part_ids - self).mapped('total_bytes')) + size
        if not 0 < size or total > config.review_max_mb * 1024 ** 2:
            raise UserError('Tổng dung lượng video vượt giới hạn phân tích hoặc file rỗng.')
        if info.get('capabilities', {}).get('canDownload') is False:
            raise UserError('Tài khoản Drive không có quyền tải video này.')
        if not info.get('mimeType', '').startswith('video/') or not info.get('md5Checksum'):
            raise UserError('File Drive không phải video được hỗ trợ hoặc chưa sẵn sàng.')
        self.write({'total_bytes': size, 'mime_type': info['mimeType'], 'checksum': info['md5Checksum']})

    def _download(self):
        if not self.total_bytes:
            self._metadata()
            return True
        path = self._path()
        start = path.stat().st_size if path.exists() else 0
        total = int(self.total_bytes)
        if start > total:
            raise UserError('File tạm vượt dung lượng nguồn. Hãy phân tích lại.')
        if start < total:
            self.review_id.last_stage = 'drive_download'
            end = min(start + CHUNK, total) - 1
            if shutil.disk_usage(path.parent).free < (end - start + 1) + 256 * 1024 ** 2:
                raise UserError('Máy chủ không đủ dung lượng tạm để phân tích.')
            with self._drive(params={'alt': 'media', 'supportsAllDrives': 'true'},
                             headers={'Range': 'bytes=%s-%s' % (start, end)}, stream=True) as response:
                if response.status_code != 206 or response.headers.get('Content-Range') != 'bytes %s-%s/%s' % (start, end, total):
                    raise UserError('Drive trả về khoảng dữ liệu không khớp; chưa ghi file.')
                # Bound memory and disk even if an upstream ignores Range/content length.
                data = response.raw.read(end - start + 2)
                if len(data) != end - start + 1:
                    raise UserError('Dữ liệu video không đủ hoặc vượt khoảng tải yêu cầu.')
            with path.open('ab') as output:
                output.write(data)
            return True
        digest = hashlib.md5()
        with path.open('rb') as source:
            for chunk in iter(lambda: source.read(CHUNK), b''):
                digest.update(chunk)
        if digest.hexdigest() != self.checksum:
            raise UserError('Video Drive đã thay đổi hoặc tải không toàn vẹn. Hãy phân tích lại.')
        self.state = 'upload'
        return True

    def _accept_file(self, data):
        info = data.get('file', data)
        name = file_name(info.get('name'))
        uri = info.get('uri', '')
        if uri != API + '/v1beta/' + name:
            raise UserError('Gemini trả về URI file không hợp lệ.')
        self.write({'gemini_name': name, 'gemini_uri': uri, 'state': 'waiting', 'upload_url': False,
                    'uploaded_bytes': self.total_bytes})
        self._remove_local()

    def _display_name(self):
        uuid = self.env['ir.config_parameter'].sudo().get_param('database.uuid', '')
        return 'kim-review-%s-%s' % (hashlib.sha256(uuid.encode()).hexdigest()[:12], self.id)

    def _upload_chunk_size(self, headers):
        """The resumable server, rather than a network tuning constant, owns alignment."""
        raw = headers.get('X-Goog-Upload-Chunk-Granularity')
        try:
            granularity = int(raw) if raw is not None else (self.upload_granularity or UPLOAD_GRANULARITY)
        except (TypeError, ValueError):
            raise UserError('Gemini trả về giới hạn phần tải không hợp lệ; chưa gửi dữ liệu video.')
        if not 0 < granularity <= 64 * 1024 ** 2:
            raise UserError('Giới hạn phần tải Gemini vượt mức hỗ trợ; chưa gửi dữ liệu video.')
        self.upload_granularity = granularity
        return ((UPLOAD_CHUNK + granularity - 1) // granularity) * granularity

    def _upload(self):
        review = self.review_id
        if not self.upload_url:
            with review._gemini('POST', '/upload/v1beta/files', json={'file': {'display_name': self._display_name()}},
                    extra_headers={'X-Goog-Upload-Protocol': 'resumable', 'X-Goog-Upload-Command': 'start',
                        'X-Goog-Upload-Header-Content-Length': str(int(self.total_bytes)),
                        'X-Goog-Upload-Header-Content-Type': self.mime_type}) as response:
                self.upload_url = safe_upload_url(response.headers.get('X-Goog-Upload-URL'))
                self._upload_chunk_size(response.headers)
                self.uploaded_bytes = 0
            return True
        url = safe_upload_url(self.upload_url)
        suffix = url[len(API):]
        with review._gemini('POST', suffix, data=b'', extra_headers={'X-Goog-Upload-Command': 'query'}) as response:
            status = response.headers.get('X-Goog-Upload-Status')
            offset = int(response.headers.get('X-Goog-Upload-Size-Received', '-1'))
            chunk_size = self._upload_chunk_size(response.headers)
        if status == 'final':
            token = None
            for _ in range(10):
                with review._gemini('GET', '/v1beta/files', params={'pageSize': 100, **({'pageToken': token} if token else {})}) as response:
                    page = response.json()
                found = next((item for item in page.get('files', []) if item.get('displayName') == self._display_name()), None)
                if found:
                    self._accept_file(found)
                    return True
                token = page.get('nextPageToken')
                if not token:
                    break
            raise UserError('Phiên Gemini đã hoàn tất nhưng chưa tìm thấy file. Hãy phân tích lại.')
        total = int(self.total_bytes)
        if status != 'active' or not 0 <= offset <= total:
            raise UserError('Phiên upload Gemini không còn hợp lệ. Hãy phân tích lại.')
        if offset != total and offset % self.upload_granularity:
            raise UserError('Gemini trả tiến độ không căn theo giới hạn phần tải; chưa gửi tiếp để tránh sai dữ liệu.')
        if offset < self.uploaded_bytes:
            raise UserError('Tiến độ Gemini lùi so với mốc đã xác nhận; chưa gửi tiếp để tránh sai dữ liệu.')
        if offset > self.uploaded_bytes:
            # A lost chunk response is not a stalled upload if the server confirms
            # more bytes. Budget consecutive failures without progress, not progress.
            self.uploaded_bytes = offset
            review.write({'attempts': 0, 'next_attempt': False})
        chunk = b''
        if offset < total:
            with self._path().open('rb') as source:
                source.seek(offset)
                chunk = source.read(min(chunk_size, total - offset))
        if len(chunk) != min(chunk_size, total - offset):
            raise UserError('File video tạm bị thiếu dữ liệu. Cần tải lại Drive trước khi gửi tiếp.')
        final = offset + len(chunk) == total
        with review._gemini('POST', suffix, data=chunk, extra_headers={
                'X-Goog-Upload-Offset': str(offset), 'X-Goog-Upload-Command': 'upload, finalize' if final else 'upload',
                'Content-Type': self.mime_type}, request_timeout=(10, 120)) as response:
            if final:
                self._accept_file(response.json())
        return True

    def _step(self):
        if self.state == 'download':
            return self._download()
        if self.state == 'upload':
            return self._upload()
        with self.review_id._gemini('GET', '/v1beta/' + file_name(self.gemini_name)) as response:
            info = response.json()
        if info.get('state') == 'ACTIVE':
            raw_duration = info.get('videoMetadata', {}).get('videoDuration', '')
            if not re.fullmatch(r'[0-9]+(?:\.[0-9]+)?s', raw_duration):
                raise UserError('Gemini chưa trả thời lượng video; không thể tính tỷ lệ dạy/học.')
            duration = float(raw_duration[:-1])
            if not math.isfinite(duration) or duration <= 0:
                raise UserError('Thời lượng video không hợp lệ.')
            self.write({'state': 'ready', 'duration': duration})
            return True
        if info.get('state') != 'PROCESSING':
            raise UserError('Gemini không xử lý được video nguồn.')
        return False

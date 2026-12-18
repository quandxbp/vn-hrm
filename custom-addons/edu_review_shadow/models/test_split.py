"""Tách bài Speaking Test, step 1 (approved 15/12/2026): one segment per student, marked by giáo vụ.

Kim Worker makes a 480p preview of every Drive part (/v1/splits) and keeps the sources until it expires,
so the later cut needs no second upload (step 2, models/test_video.py). Odoo stores only the segments. A segment names a student
without adding an attendee: attendance drives tuition and payroll, a test split must not touch them.
"""
import hashlib
import json
import logging
import time
from datetime import datetime, timedelta

from odoo import api, fields, models
from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.addons.edu_session_review.models.report import clock

from .highlight import duration_text
from .shadow import LOCK, STEP_SECONDS, ShadowError

_logger = logging.getLogger(__name__)
SPLIT_LOCK = 2             # third advisory key; reviews hold (LOCK, 0), highlight clips (LOCK, 1)
MIN_SECONDS, MAX_SECONDS, MAX_SEGMENTS = 5, 30 * 60, 60
ERRORS = {'preview_failed': 'không tạo được bản xem trước', 'disk': 'Kim Worker hết dung lượng',
          'drive_changed': 'link Drive đã thay đổi', 'drive_download_denied': 'tài khoản Drive không có quyền tải video',
          'drive_not_ready': 'video trên Drive chưa sẵn sàng', 'drive_metadata_http_404': 'không tìm thấy video trên Drive',
          'expired': 'quá thời gian chờ xử lý', 'parts_count': 'buổi học cần từ 1 đến 10 link Drive',
          'no_speech': 'không nghe được lời nói trong video', 'no_segments': 'không nghe thấy câu hỏi tên học sinh',
          'proposal_failed': 'lỗi khi nghe video', 'proposal_missing': 'Kim Worker chưa hỗ trợ đề xuất đoạn',
          'worker_conflict:not_done': 'Kim Worker chưa xong bản xem trước',
          'worker_job_missing': 'bản xem trước không còn trên Kim Worker'}


def position(part, seconds):
    return 'P%s %s' % (part, clock(seconds))


class SessionSplitJob(models.Model):
    _name = 'edu.session.split.job'
    _description = 'Bản xem trước để tách bài Speaking Test'
    _order = 'id desc'
    _rec_name = 'job_key'

    session_id = fields.Many2one('edu.session', 'Buổi học', required=True, readonly=True, index=True,
                                 ondelete='cascade')
    requested_by = fields.Many2one('res.users', 'Người yêu cầu', readonly=True)
    job_key = fields.Char('Mã tác vụ worker', required=True, readonly=True, copy=False)
    source_signature = fields.Char(required=True, readonly=True)
    parts_json = fields.Json(readonly=True, copy=False)
    durations_json = fields.Json('Thời lượng từng phần', readonly=True, copy=False)
    state = fields.Selection([('upload', 'Đang gửi video'), ('waiting', 'Đang tạo bản xem trước'), ('done', 'Xong'),
                              ('failed', 'Lỗi')], 'Trạng thái', default='upload', required=True, readonly=True,
                             index=True)
    uploaded_mb = fields.Integer('Đã gửi (MB)', readonly=True)
    total_mb = fields.Integer('Tổng (MB)', readonly=True)
    worker_progress = fields.Float(readonly=True)
    error = fields.Char('Lỗi', readonly=True)
    failures = fields.Integer(readonly=True)
    next_check = fields.Datetime(readonly=True)
    expires_at = fields.Datetime('Hết hạn', readonly=True)
    # AI proposal (16/12/2026): Kim Worker suggests one segment per student; giáo vụ checks before saving.
    proposal_state = fields.Selection([('waiting', 'AI đang đề xuất'), ('done', 'AI đã đề xuất'),
                                       ('failed', 'AI không đề xuất được')], 'Đề xuất AI', readonly=True, index=True)
    proposal_json = fields.Json('Các đoạn AI đề xuất', readonly=True, copy=False)
    proposal_error = fields.Char('Lỗi đề xuất AI', readonly=True)

    _sql_constraints = [('job_key_unique', 'unique(job_key)', 'Yêu cầu này vừa được gửi.')]

    def _path(self):
        return '/v1/splits/' + self.job_key

    def _spec(self):
        spec = {'parts': [{k: p[k] for k in ('number', 'size', 'md5')} for p in self.parts_json]}
        if self.proposal_state:     # needs Kim Worker with split_ai (16/12/2026): deploy the worker first
            spec['propose'] = True
        return spec

    def _available(self):
        self.ensure_one()
        return bool(self.state == 'done' and self.expires_at and self.expires_at > fields.Datetime.now()
                    and self.source_signature == self.session_id._review_signature())

    def _status(self):
        """One line for the editor."""
        self.ensure_one()
        if self.state == 'done':
            if self.source_signature != self.session_id._review_signature():
                return 'Link Drive đã thay đổi sau khi tạo bản xem trước. Hãy tạo lại.'
            if not self._available():
                return 'Bản xem trước đã hết hạn và đã được xóa. Hãy tạo lại.'
            return 'Bản xem trước dùng được đến %s.' % fields.Datetime.context_timestamp(
                self, self.expires_at).strftime('%d/%m/%Y')
        if self.state == 'failed':
            return 'Lỗi: %s.' % ERRORS.get(self.error, self.error or 'không rõ')
        if self.state == 'waiting':
            return 'Kim Worker đang tạo bản xem trước (%s%%). Thường mất 5–15 phút.' % int(self.worker_progress * 100)
        if self.uploaded_mb:
            return 'Đang gửi video cho Kim Worker: %s/%s MB.' % (self.uploaded_mb, self.total_mb)
        return 'Đang chờ gửi video cho Kim Worker.'

    def _proposal_status(self):
        self.ensure_one()
        if self.proposal_state == 'waiting':
            return ('AI đang nghe video để đề xuất các đoạn, thường mất 30–60 phút (lâu hơn khi Kim Worker đang '
                    'làm nhận xét buổi khác). Có thể xem video và chia tay trong lúc chờ.')
        if self.proposal_state == 'done':
            return ('AI đề xuất %s đoạn. Kiểm tra tên, điểm đầu và điểm cuối từng đoạn rồi bấm Lưu.'
                    % len(self.proposal_json or []))
        if self.proposal_state == 'failed':
            return 'AI không đề xuất được: %s. Hãy chia đoạn tay.' % ERRORS.get(
                self.proposal_error, self.proposal_error or 'không rõ')
        return ''

    def _fail(self, code):
        self.write({'state': 'failed', 'error': code[:120]})

    def _upload(self, deadline):
        Shadow = self.env['edu.session.review.shadow'].sudo()
        if self.source_signature != self.session_id._review_signature():
            self._fail('drive_changed')
            return
        if not self.parts_json:
            parts = Shadow._drive_parts(self.session_id._review_sources())
            self.write({'parts_json': parts, 'total_mb': sum(p['size'] for p in parts) // 2 ** 20})
        complete, sent = Shadow._send_parts(self._path(), self._spec(), self.parts_json, deadline)
        self.uploaded_mb = sent // 2 ** 20
        if complete:
            Shadow._job(Shadow._worker('POST', self._path() + '/start'))
            self.state = 'waiting'

    def _poll(self):
        Shadow = self.env['edu.session.review.shadow'].sudo()
        job = Shadow._job(Shadow._worker('GET', self._path()))
        result = job.get('result') or {}
        previews = result.get('previews') or []
        ready = bool(previews) and all(p.get('state') == 'done' for p in previews) and not job.get('purged')
        expires = result.get('expires')
        expires = datetime.utcfromtimestamp(int(expires)) if expires else False
        if self.state == 'waiting':
            if not ready:
                if job['state'] in ('done', 'failed', 'cancelled'):
                    self._fail(job.get('error') or 'expired')
                else:
                    self.worker_progress = job.get('progress') or 0
                return
            # With a proposal the previews come first and the worker job keeps running for the AI.
            self.write({'state': 'done', 'error': False, 'worker_progress': 1, 'expires_at': expires,
                        'durations_json': {str(p['number']): float(p['duration']) for p in previews}})
        if self.proposal_state != 'waiting':
            return
        proposal = result.get('proposal') or {}
        if proposal.get('state') == 'done':
            self.write({'proposal_state': 'done', 'proposal_error': False, 'expires_at': expires or self.expires_at,
                        'proposal_json': [self._clean_proposal(row) for row in proposal.get('segments') or []]})
        elif proposal.get('state') == 'failed':
            self.write({'proposal_state': 'failed', 'proposal_error': (proposal.get('error') or 'proposal_failed')[:120]})
        elif job['state'] in ('failed', 'cancelled') or job.get('purged'):
            self.write({'proposal_state': 'failed', 'proposal_error': 'expired'})
        elif job['state'] == 'done':        # a worker without split_ai finished without it
            self.write({'proposal_state': 'failed', 'proposal_error': 'proposal_missing'})

    @staticmethod
    def _clean_proposal(row):
        return {'start_part': int(row['start_part']), 'start_seconds': float(row['start_seconds']),
                'end_part': int(row['end_part']), 'end_seconds': float(row['end_seconds']),
                'heard_name': str(row.get('heard_name') or '')[:120], 'closed': bool(row.get('closed'))}

    def _request_proposal(self):
        """Ask the worker to propose segments on a finished preview job (its sources are still there)."""
        Shadow = self.env['edu.session.review.shadow'].sudo()
        Shadow._job(Shadow._worker('POST', self._path() + '/propose'))
        self.write({'proposal_state': 'waiting', 'proposal_error': False, 'proposal_json': False})

    def _advance(self, deadline):
        """One step. Every worker call is idempotent for the job key, so a lost answer is simply asked again."""
        self.ensure_one()
        try:
            if self.state == 'upload':
                self._upload(deadline)
            elif self.state == 'waiting' or self.proposal_state == 'waiting':
                self._poll()
            if self.failures:
                self.write({'failures': 0, 'next_check': False})
        except (ShadowError, UserError) as exc:
            code = getattr(exc, 'code', str(exc))
            _logger.warning('split job %s step failed: %s', self.id, code if isinstance(exc, ShadowError) else 'UserError')
            if not getattr(exc, 'retry', True) or self.failures >= 5:
                if self.state == 'done':        # only the proposal is lost; the previews stay usable
                    self.write({'proposal_state': 'failed', 'proposal_error': code[:120], 'failures': 0,
                                'next_check': False})
                else:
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
        cr.execute('SELECT pg_try_advisory_lock(%s, %s)', [LOCK, SPLIT_LOCK])
        if not cr.fetchone()[0]:
            return
        try:
            jobs = self.search(['|', ('state', 'in', ('upload', 'waiting')), '&', ('state', '=', 'done'),
                                ('proposal_state', '=', 'waiting'), '|', ('next_check', '=', False),
                                ('next_check', '<=', fields.Datetime.now())], order='id')
            deadline = time.monotonic() + STEP_SECONDS
            for job in jobs.sorted(lambda j: (j.state == 'upload', j.id)):     # quick polls first
                if job.state == 'upload' and time.monotonic() > deadline:
                    break
                job._advance(deadline)
                cr.commit()
            self.env['edu.session.test.video']._cron_cuts()     # step 2: cut requests and results
        finally:
            cr.execute('SELECT pg_advisory_unlock(%s, %s)', [LOCK, SPLIT_LOCK])

    def _open_preview(self, number, byte_range=None):
        """The worker's preview of one part as an open stream, or None when it is gone."""
        self.ensure_one()
        if not self._available() or str(number) not in (self.durations_json or {}):
            return None
        answer = self.env['edu.session.review.shadow'].sudo()._worker(
            'GET', '%s/previews/%s' % (self._path(), number), stream=True, timeout=(10, 300),
            headers={'Range': byte_range} if byte_range else {})
        if answer.status_code in (200, 206):
            return answer
        answer.close()
        if answer.status_code == 404:
            return None
        raise ShadowError('worker_http_%s' % answer.status_code)


class SessionTestSegment(models.Model):
    _name = 'edu.session.test.segment'
    _description = 'Đoạn bài Speaking Test của một học sinh'
    _order = 'session_id, start_part, start_seconds, id'
    _rec_name = 'label'

    session_id = fields.Many2one('edu.session', 'Buổi học', required=True, index=True, ondelete='cascade')
    sequence = fields.Integer('STT', default=1)
    student_id = fields.Many2one('edu.student', 'Học sinh', ondelete='set null', index=True)
    heard_name = fields.Char('Tên nghe được', help='Tên giáo viên gọi trong video, để giáo vụ đối chiếu.')
    start_part = fields.Integer('Phần bắt đầu', required=True)
    start_seconds = fields.Float('Bắt đầu (giây)', digits=(10, 1), required=True)
    end_part = fields.Integer('Phần kết thúc', required=True)
    end_seconds = fields.Float('Kết thúc (giây)', digits=(10, 1), required=True)
    source_signature = fields.Char(readonly=True)
    label = fields.Char('Đoạn', compute='_compute_label')

    @api.depends('start_part', 'start_seconds', 'end_part', 'end_seconds', 'student_id', 'heard_name')
    def _compute_label(self):
        for segment in self:
            segment.label = '%s · %s → %s' % (segment.student_id.name or segment.heard_name or 'Chưa chọn học sinh',
                                              position(segment.start_part, segment.start_seconds),
                                              position(segment.end_part, segment.end_seconds))

    @api.constrains('start_part', 'start_seconds', 'end_part', 'end_seconds')
    def _check_order(self):
        for segment in self:
            if (segment.start_seconds < 0 or segment.end_seconds < 0 or segment.end_part < segment.start_part or (
                    segment.end_part == segment.start_part and segment.end_seconds <= segment.start_seconds)):
                raise ValidationError('Đoạn %s phải kết thúc sau khi bắt đầu.' % segment.label)


class SessionTestSplit(models.Model):
    _inherit = 'edu.session'

    test_segment_ids = fields.One2many('edu.session.test.segment', 'session_id', 'Đoạn bài test',
                                       groups='edu_gvnn.group_edu_manager')
    test_segment_count = fields.Integer('Số đoạn bài test', compute='_compute_test_segment_count',
                                        groups='edu_gvnn.group_edu_manager')

    @api.depends('test_segment_ids')
    def _compute_test_segment_count(self):
        for session in self:
            session.test_segment_count = len(session.sudo().test_segment_ids)

    def _check_test_split_access(self):
        self.ensure_one()
        if not self.env.user.has_group('edu_gvnn.group_edu_manager'):
            raise AccessError('Chỉ quản lý GVNN được tách bài Speaking Test.')
        self.check_access_rights('read')
        self.check_access_rule('read')
        if self.session_type != 'testing':
            raise UserError('Chỉ buổi testing mới tách bài theo từng học sinh.')

    def action_open_test_split(self):
        self._check_test_split_access()
        return {'type': 'ir.actions.client', 'tag': 'edu_test_split_editor', 'name': 'Tách bài Speaking Test',
                'params': {'session_id': self.id}, 'context': {'active_id': self.id}}

    def _test_split_job(self):
        return self.env['edu.session.split.job'].sudo().search([('session_id', '=', self.id)], limit=1)

    def _test_split_durations(self, job=None):
        """{part number: seconds}: from the preview, else from an AI report on the same links."""
        job = job if job is not None else self._test_split_job()
        if job and job.source_signature == self._review_signature() and job.durations_json:
            return {int(k): v for k, v in job.durations_json.items()}
        signature = self._review_signature()
        for review in self.sudo().ai_review_ids.filtered(lambda r: r.source_signature == signature):
            durations = {p.number: p.duration for p in review.part_ids if p.duration}
            if durations:
                return durations
        return {}

    def test_split_data(self):
        """Everything the editor shows. Called by the client action."""
        self._check_test_split_access()
        job = self._test_split_job()
        durations = self._test_split_durations(job)
        available = bool(job) and job._available()
        parts = [{'number': source['number'], 'duration': durations.get(source['number']) or 0,
                  'preview_url': '/edu-test-split/preview/%s/%s' % (self.id, source['number']) if available else False}
                 for source in self._review_sources()]
        segments = self.sudo().test_segment_ids.sorted(lambda s: (s.start_part, s.start_seconds, s.id))
        signature = self._review_signature()
        return {
            'session': {'id': self.id, 'title': '%s · %s · %s' % (
                self.teacher_id.name or '', self.date.strftime('%d/%m/%Y') if self.date else '',
                self.display_name or '')},
            'parts': parts,
            'preview': {'available': available, 'state': job.state if job else False,
                        'pending': bool(job) and job.state in ('upload', 'waiting'),
                        'status': job._status() if job else 'Chưa có bản xem trước.'},
            'proposal': {'state': job.proposal_state if available else False,
                         'pending': available and job.proposal_state == 'waiting',
                         'can_request': available and job.proposal_state in (False, 'failed'),
                         'status': job._proposal_status() if available else '',
                         'segments': self._test_split_proposal(job) if available else []},
            'segments': [{'id': s.id, 'student_id': s.student_id.id or False, 'student_name': s.student_id.name or '',
                          'heard_name': s.heard_name or '', 'start_part': s.start_part,
                          'start_seconds': s.start_seconds, 'end_part': s.end_part, 'end_seconds': s.end_seconds,
                          'outdated': bool(s.source_signature and s.source_signature != signature)}
                         for s in segments],
            'students': [{'id': st.id, 'name': st.name} for st in self.sudo().attendee_ids.student_id],
        }

    def _test_split_proposal(self, job):
        """The AI's segments for the editor, with a student only when one name matches exactly one student."""
        if job.proposal_state != 'done':
            return []
        Student = self.env['edu.student']
        rows = []
        for row in job.proposal_json or []:
            student = Student
            for name in (row.get('heard_name') or '').split(' / '):
                if name.strip():
                    found = Student.search([('name', '=ilike', name.strip())], limit=2)
                    if len(found) == 1:
                        student = found
                        break
            rows.append(dict(row, student_id=student.id or False, student_name=student.name or ''))
        return rows

    def test_split_request_proposal(self):
        """AI proposal on the current preview (made before the AI existed, or after a failed try)."""
        self._check_test_split_access()
        job = self._test_split_job()
        if not job or not job._available():
            return self.test_split_request_preview()
        if job.proposal_state in (False, 'failed'):
            self.env['edu.session.review.shadow'].sudo()._ready()
            if not self.env.ref('edu_review_shadow.cron_split_previews').sudo().active:
                raise UserError('Chức năng bản xem trước chưa được bật trên máy chủ này. Hãy nhờ quản trị viên kiểm tra.')
            try:
                job._request_proposal()
            except ShadowError as exc:
                raise UserError('Kim Worker chưa nhận yêu cầu: %s. Hãy thử lại sau.' % ERRORS.get(exc.code, exc.code))
        return self.test_split_data()

    def test_split_request_preview(self):
        self._check_test_split_access()
        Shadow = self.env['edu.session.review.shadow'].sudo()
        Shadow._ready()
        if not self.env.ref('edu_review_shadow.cron_split_previews').sudo().active:
            raise UserError('Chức năng bản xem trước chưa được bật trên máy chủ này. Hãy nhờ quản trị viên kiểm tra.')
        sources = self._review_sources()
        if not sources:
            raise UserError('Buổi học chưa có link Google Drive.')
        if len(sources) > 10:
            raise UserError('Mỗi buổi hỗ trợ tối đa 10 phần video.')
        job = self._test_split_job()
        if job and (job.state in ('upload', 'waiting') or job._available()):
            return self.test_split_data()
        Job = self.env['edu.session.split.job'].sudo()
        signature = self._review_signature()
        # The number of earlier requests makes a new worker job after expiry; a double click gets the same key.
        payload = json.dumps([self.id, signature, Job.search_count([('session_id', '=', self.id)])])
        Job.create({'session_id': self.id, 'source_signature': signature, 'requested_by': self.env.uid,
                    'proposal_state': 'waiting',
                    'job_key': 'split-%s-%s' % (self.id, hashlib.sha256(payload.encode()).hexdigest()[:16])})
        return self.test_split_data()

    def test_split_save(self, segments):
        """Replace the segments with the editor's list [{student_id, heard_name, start_part, start_seconds,
        end_part, end_seconds}]. Attendance, tuition and payroll are never touched."""
        self._check_test_split_access()
        if not isinstance(segments, list) or len(segments) > MAX_SEGMENTS:
            raise ValidationError('Mỗi buổi tối đa %s đoạn.' % MAX_SEGMENTS)
        durations = self._test_split_durations()
        numbers = [source['number'] for source in self._review_sources()]
        if not numbers:
            raise UserError('Buổi học chưa có link Google Drive.')
        order = {number: index for index, number in enumerate(numbers)}

        def check(part, seconds):
            if part not in order:
                raise ValidationError('Không có phần video %s.' % part)
            limit = durations.get(part)
            if seconds < 0 or (limit and seconds > limit + 1):
                raise ValidationError('Mốc %s nằm ngoài phần %s (dài %s).' % (
                    position(part, seconds), part, clock(int(limit or 0))))
            return order[part], min(seconds, limit or seconds)

        def length(row):
            """Seconds covered, or None when a part on the way has no known duration."""
            first, last = order[row['start_part']], order[row['end_part']]
            if first == last:
                return row['end_seconds'] - row['start_seconds']
            middle = [durations.get(n) for n in numbers[first:last]]
            if not all(middle):
                return None
            return sum(middle) - row['start_seconds'] + row['end_seconds']

        rows = []
        for item in segments:
            try:
                row = {'student_id': int(item.get('student_id') or 0) or False,
                       'heard_name': (item.get('heard_name') or '').strip()[:120] or False,
                       'start_part': int(item['start_part']), 'start_seconds': round(float(item['start_seconds']), 1),
                       'end_part': int(item['end_part']), 'end_seconds': round(float(item['end_seconds']), 1)}
            except (KeyError, TypeError, ValueError):
                raise ValidationError('Dữ liệu đoạn không hợp lệ.')
            start, end = check(row['start_part'], row['start_seconds']), check(row['end_part'], row['end_seconds'])
            label = '%s → %s' % (position(row['start_part'], row['start_seconds']),
                                 position(row['end_part'], row['end_seconds']))
            if end <= start:
                raise ValidationError('Đoạn %s phải kết thúc sau khi bắt đầu.' % label)
            seconds = length(row)
            if seconds is not None and not MIN_SECONDS <= seconds <= MAX_SECONDS:
                raise ValidationError('Đoạn %s dài %s; mỗi đoạn phải từ 5 giây đến 30 phút.' % (
                    label, duration_text(int(seconds))))
            rows.append((start, end, label, row))
        rows.sort(key=lambda r: r[0])
        for before, after in zip(rows, rows[1:]):
            if after[0][0] < before[1][0] or (after[0][0] == before[1][0] and after[0][1] < before[1][1] - 0.5):
                raise ValidationError('Hai đoạn %s và %s chồng lên nhau.' % (before[2], after[2]))
        students = self.env['edu.student'].browse({r[3]['student_id'] for r in rows if r[3]['student_id']})
        if len(students.exists()) != len(students):
            raise ValidationError('Có học sinh không còn trong hệ thống.')
        signature = self._review_signature()
        Segment = self.env['edu.session.test.segment'].sudo()
        Segment.search([('session_id', '=', self.id)]).unlink()
        Segment.create([dict(row, session_id=self.id, sequence=n, source_signature=signature)
                        for n, (_s, _e, _l, row) in enumerate(rows, 1)])
        return self.test_split_data()

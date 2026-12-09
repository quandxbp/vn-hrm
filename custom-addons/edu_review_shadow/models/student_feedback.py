"""Per-student review written by Kim Worker (approved 09/12/2026, addon 17.0.1.8.0).

Internal first; later shared with parents, hence gentle wording and a manager approval step.
The worker separates voices (speaker diarization on the VPS), attributes each turn to the teacher or a
student, computes the numbers and asks the LLM for the comments (names pseudonymized). Here we only
validate, store and show it. One row per (report, student); managers may edit the text and approve it.
A new worker run replaces draft rows only: an approved row is never overwritten.
"""
import re

from markupsafe import Markup

from odoo import api, fields, models
from odoo.addons.edu_session_review.models.report import clock, timestamp

from .highlight import youtube_at

LEVELS = [('good', 'Tốt'), ('ok', 'Đạt'), ('needs_work', 'Cần cố gắng'), ('insufficient', 'Chưa đủ dữ liệu')]
LEVEL_KEYS = {k for k, _ in LEVELS}
CRITERIA = [('participation', 'Tham gia và tương tác'), ('listening', 'Nghe hiểu và phản hồi'),
            ('speaking', 'Nói thành câu'), ('vocabulary', 'Từ vựng và mẫu câu của bài')]
ATTRIBUTION = {'voice': 'tách giọng nói', 'names': 'tách giọng nói và gọi tên',
               'inferred': 'tách giọng nói (suy ra)', 'shared': 'chung thiết bị, gán theo lượt gọi tên'}
STATUS = {'ok': False, 'no_students': 'Buổi học không có danh sách học sinh.',
          'too_little_speech': 'Học sinh nói quá ít để nhận xét.',
          'roles_uncertain': 'Chưa tách được giọng giáo viên và học sinh trong video.',
          'quota': 'Hết hạn mức Gemini miễn phí trong ngày; có thể bấm "Nhận xét học sinh" để chạy lại.',
          'diarization_off': 'Máy Kim Worker chưa bật tách giọng nói.'}
KEY = re.compile(r'student_([0-9]{1,12})')
TOKEN = re.compile(r'\[student_([0-9]{1,12})\]')
STAT_KEYS = ('talk_seconds', 'turns', 'words', 'longest_words', 'called', 'answered')


def _text(value, limit):
    return ' '.join(str(value or '').split())[:limit] if isinstance(value, str) else ''


def _spans(items, durations):
    out = []
    for span in items if isinstance(items, list) else []:
        try:
            part, start, end = span['part'], timestamp(span['start']), timestamp(span['end'])
        except (KeyError, TypeError, ValueError):
            continue
        if type(part) is int and part in durations and 0 <= start < end <= durations[part] + 1:
            out.append({'part': part, 'start': clock(start), 'end': clock(end)})
    return out[:3]


def clean_student_feedback(payload, durations):
    """(status, [entry]) from the worker's 'student_feedback' key; malformed parts are dropped."""
    if not isinstance(payload, dict):
        return 'invalid', []
    status = _text(payload.get('status'), 60) or 'invalid'
    entries = []
    for item in payload.get('students') if isinstance(payload.get('students'), list) else []:
        match = KEY.fullmatch(str(item.get('key'))) if isinstance(item, dict) else None
        if not match or any(e['student_id'] == int(match.group(1)) for e in entries):
            continue
        stats = item.get('stats') if isinstance(item.get('stats'), dict) else {}
        levels = item.get('levels') if isinstance(item.get('levels'), dict) else {}
        entry = {'student_id': int(match.group(1)), 'key': match.group(0),
                 'sufficient': item.get('sufficient') is True,
                 'attribution': _text(item.get('attribution'), 60),
                 'stats': {k: int(stats[k]) for k in STAT_KEYS
                           if type(stats.get(k)) in (int, float) and 0 <= stats[k] < 10 ** 6},
                 'avg_words': float(stats['avg_words']) if type(stats.get('avg_words')) in (int, float) else 0.0,
                 'levels': {c: levels.get(c) if levels.get(c) in LEVEL_KEYS else 'insufficient' for c, _ in CRITERIA},
                 'parent_summary': _text(item.get('parent_summary'), 900),
                 'home_practice': [t for t in (_text(x, 300) for x in item.get('home_practice') or []) if t][:3],
                 'language_used': [t for t in (_text(x, 120) for x in item.get('language_used') or []) if t][:8]}
        for name, limit in (('strengths', 3), ('improvements', 2)):
            points = []
            for point in item.get(name) if isinstance(item.get(name), list) else []:
                if isinstance(point, dict) and _text(point.get('comment'), 400):
                    spans = _spans(point.get('evidence'), durations)
                    if spans:
                        points.append({'comment': _text(point.get('comment'), 400), 'evidence': spans})
            entry[name] = points[:limit]
        if not entry['sufficient'] or not entry['parent_summary']:
            entry.update(sufficient=False, parent_summary='', strengths=[], improvements=[], home_practice=[],
                         language_used=[], levels={c: 'insufficient' for c, _ in CRITERIA})
        entries.append(entry)
    return status, entries[:20]


def call_name(student):
    """What the teacher and parents call the child: English name, else the Vietnamese given name."""
    if student.name_en:
        return ' '.join(student.name_en.split())
    words = (student.name_vi or student.display_name or '').split()
    return words[-1].title() if words else 'Con'


def apply_student_feedback(review, status, entries):
    """Store the worker's per-student review on `review`. Approved rows stay as they are."""
    Feedback = review.env['edu.session.student.feedback'].sudo()
    Student = review.env['edu.student'].sudo().with_context(active_test=False)
    roster = {row.get('key') for row in review.roster_snapshot or []}
    students = Student.browse([e['student_id'] for e in entries if e['key'] in roster]).exists()
    names = {'student_%s' % s.id: call_name(s) for s in students}

    def named(text):
        return TOKEN.sub(lambda m: names.get('student_%s' % m.group(1), 'con'), text or '')

    review.student_feedback_status = status
    created = 0
    for entry in entries:
        if entry['key'] not in names:
            continue
        current = review.student_feedback_ids.filtered(lambda f: f.student_id.id == entry['student_id'])
        if current.filtered(lambda f: f.state == 'reviewed'):
            continue
        current.unlink()
        values = {'review_id': review.id, 'student_id': entry['student_id'], 'sufficient': entry['sufficient'],
                  'attribution': entry['attribution'], 'avg_words': entry['avg_words'],
                  'parent_summary': named(entry['parent_summary']),
                  'strengths': '\n'.join('• ' + named(p['comment']) for p in entry['strengths']),
                  'improvements': '\n'.join('• ' + named(p['comment']) for p in entry['improvements']),
                  'home_practice': '\n'.join('• ' + named(t) for t in entry['home_practice']),
                  'language_used': ', '.join(entry['language_used']),
                  'ai_json': dict(entry, parent_summary=named(entry['parent_summary']))}
        values.update({'level_%s' % c: entry['levels'][c] for c, _ in CRITERIA})
        values.update({k: entry['stats'].get(k, 0) for k in STAT_KEYS})
        Feedback.create(values)
        created += 1
    return created


class StudentFeedback(models.Model):
    _name = 'edu.session.student.feedback'
    _description = 'Nhận xét học sinh (AI)'
    _order = 'session_date desc, id desc'
    _rec_name = 'student_id'

    review_id = fields.Many2one('edu.session.review', 'Nhận xét AI', required=True, ondelete='cascade', index=True,
                                readonly=True)
    session_id = fields.Many2one(related='review_id.session_id', store=True, string='Buổi học', index=True)
    session_date = fields.Date(related='session_id.date', store=True, string='Ngày học')
    teacher_id = fields.Many2one(related='session_id.teacher_id', string='Giáo viên')
    student_id = fields.Many2one('edu.student', 'Học sinh', required=True, index=True, readonly=True)
    state = fields.Selection([('draft', 'Nháp AI'), ('reviewed', 'Đã duyệt')], 'Trạng thái', default='draft',
                             required=True, readonly=True)
    reviewed_by = fields.Many2one('res.users', 'Người duyệt', readonly=True)
    reviewed_at = fields.Datetime('Duyệt lúc', readonly=True)
    sufficient = fields.Boolean('Đủ dữ liệu', readonly=True)
    attribution = fields.Char('Cách nhận ra giọng học sinh', readonly=True)
    attribution_label = fields.Char('Nhận ra giọng bằng', compute='_compute_labels')
    level_participation = fields.Selection(LEVELS, 'Tham gia và tương tác')
    level_listening = fields.Selection(LEVELS, 'Nghe hiểu và phản hồi')
    level_speaking = fields.Selection(LEVELS, 'Nói thành câu')
    level_vocabulary = fields.Selection(LEVELS, 'Từ vựng và mẫu câu')
    parent_summary = fields.Text('Tóm tắt cho phụ huynh')
    strengths = fields.Text('Con đã làm tốt')
    improvements = fields.Text('Cần luyện thêm')
    home_practice = fields.Text('Gợi ý luyện ở nhà')
    language_used = fields.Text('Từ / mẫu câu con tự nói được')
    talk_seconds = fields.Integer('Thời gian nói (giây)', readonly=True)
    turns = fields.Integer('Số lượt nói', readonly=True)
    words = fields.Integer('Số từ', readonly=True)
    avg_words = fields.Float('Từ trung bình mỗi lượt', digits=(6, 1), readonly=True)
    longest_words = fields.Integer('Câu dài nhất (từ)', readonly=True)
    called = fields.Integer('Được gọi tên', readonly=True)
    answered = fields.Integer('Trả lời ngay sau khi gọi', readonly=True)
    stats_text = fields.Char('Số liệu buổi học', compute='_compute_labels')
    ai_json = fields.Json('Bản gốc của AI', readonly=True, copy=False)
    evidence_html = fields.Html('Dẫn chứng trong video', compute='_compute_evidence_html', sanitize=True)

    _sql_constraints = [('review_student_unique', 'unique(review_id, student_id)',
                         'Mỗi học sinh chỉ có một nhận xét cho mỗi báo cáo.')]

    @api.depends('attribution', 'talk_seconds', 'turns', 'avg_words', 'called', 'answered')
    def _compute_labels(self):
        for rec in self:
            rec.attribution_label = ', '.join(ATTRIBUTION.get(a, a) for a in (rec.attribution or '').split(',')
                                              if a and a != 'none') or False
            minutes, seconds = divmod(rec.talk_seconds, 60)
            rec.stats_text = ('Nói %s phút %02d giây trong %s lượt, trung bình %s từ/lượt; được gọi tên %s lần, '
                              'trả lời ngay %s lần.' % (minutes, seconds, rec.turns, rec.avg_words, rec.called,
                                                        rec.answered)) if rec.turns or rec.called else \
                'Chưa nghe thấy con nói trong bản ghi.'

    @api.depends('ai_json', 'session_id.youtube_url', 'session_id.recording_part_ids.youtube_url')
    def _compute_evidence_html(self):
        for rec in self:
            data = rec.ai_json if isinstance(rec.ai_json, dict) else {}
            youtube = {s['number']: s['youtube'] for s in rec.session_id._recording_parts()} if data else {}
            blocks = []
            for name, title in (('strengths', 'Con đã làm tốt'), ('improvements', 'Cần luyện thêm')):
                rows = []
                for point in data.get(name) or []:
                    links = []
                    for span in point.get('evidence') or []:
                        try:
                            start = int(timestamp(span['start']))
                        except (KeyError, TypeError, ValueError):
                            continue
                        url = youtube_at(youtube.get(span.get('part')), start)
                        label = 'Phần %s · %s' % (span.get('part'), clock(start))
                        links.append(Markup('<a href="%s" target="_blank" rel="noopener noreferrer">%s</a>') % (url, label)
                                     if url else label)
                    rows.append(Markup('<li>%s <span class="text-muted">(%s)</span></li>') % (
                        point.get('comment') or '', Markup(', ').join(links)))
                if rows:
                    blocks.append(Markup('<p class="mb-1"><strong>%s</strong></p><ul>%s</ul>') % (title, Markup('').join(rows)))
            rec.evidence_html = Markup('').join(blocks) or False

    def action_mark_reviewed(self):
        self.write({'state': 'reviewed', 'reviewed_by': self.env.uid, 'reviewed_at': fields.Datetime.now()})

    def action_reset_draft(self):
        self.write({'state': 'draft', 'reviewed_by': False, 'reviewed_at': False})


class SessionReviewStudentFeedback(models.Model):
    _inherit = 'edu.session.review'

    student_feedback_ids = fields.One2many('edu.session.student.feedback', 'review_id', 'Nhận xét học sinh')
    student_feedback_status = fields.Char('Trạng thái nhận xét học sinh', readonly=True, copy=False)
    student_feedback_note = fields.Char('Ghi chú nhận xét học sinh', compute='_compute_student_feedback_note')

    @api.depends('student_feedback_status', 'student_feedback_ids')
    def _compute_student_feedback_note(self):
        for review in self:
            status = review.student_feedback_status or ''
            note = STATUS.get(status, 'Chưa tạo được nhận xét học sinh (%s).' % status if status else False)
            if not status and not review.student_feedback_ids and review.state == 'done':
                note = 'Báo cáo này chưa có nhận xét học sinh. Bấm "Nhận xét học sinh" để Kim Worker tạo.'
            review.student_feedback_note = note

    def action_student_feedback(self):
        self.ensure_one()
        return self.session_id._find_highlights(self)


class SessionStudentFeedback(models.Model):
    _inherit = 'edu.session'

    ai_student_feedback_ids = fields.One2many(related='ai_review_id.student_feedback_ids', string='Nhận xét học sinh',
                                              groups='edu_gvnn.group_edu_manager')
    ai_student_feedback_note = fields.Char(related='ai_review_id.student_feedback_note',
                                           groups='edu_gvnn.group_edu_manager')

    def action_student_feedback(self):
        self.ensure_one()
        return self._find_highlights(self.sudo().ai_review_id)


class StudentStudentFeedback(models.Model):
    _inherit = 'edu.student'

    session_feedback_ids = fields.One2many('edu.session.student.feedback', 'student_id', 'Nhận xét buổi học',
                                           groups='edu_gvnn.group_edu_manager')

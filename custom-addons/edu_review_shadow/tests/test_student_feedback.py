from unittest.mock import patch

from odoo.tests import tagged

from . import test_shadow
from ..models import student_feedback

shadow_module = test_shadow.shadow_module


def payload(student, **entry):
    item = {'key': 'student_%s' % student.id, 'sufficient': True, 'attribution': 'voice',
            'stats': {'talk_seconds': 95, 'turns': 12, 'words': 80, 'avg_words': 6.7, 'longest_words': 14,
                      'called': 6, 'answered': 5},
            'levels': {'participation': 'good', 'listening': 'ok', 'speaking': 'needs_work', 'vocabulary': 'good'},
            'parent_summary': '[student_%s] tham gia sôi nổi, con trả lời đủ câu.' % student.id,
            'strengths': [{'comment': 'Con tự nói được câu "I like dogs"',
                           'evidence': [{'part': 1, 'start': '01:00', 'end': '01:05'}]},
                          {'comment': 'Không có dẫn chứng hợp lệ', 'evidence': [{'part': 9, 'start': '00:01', 'end': '00:02'}]}],
            'improvements': [{'comment': 'Con cần luyện thêm câu dài', 'evidence': [{'part': 1, 'start': '05:00', 'end': '05:04'}]}],
            'home_practice': ['Cùng con nói 3 câu "I like ... because ..."'], 'language_used': ['I like dogs']}
    item.update(entry)
    return {'status': 'ok', 'students': [item]}


@tagged('post_install', '-at_install')
class TestStudentFeedback(test_shadow.ShadowBase):
    VALUES = test_shadow.TestOfficialWorkerReview.VALUES

    def setUp(self):
        super().setUp()
        self.student = self.session.attendee_ids.student_id

    def test_clean_drops_malformed_and_unsupported_parts(self):
        status, entries = student_feedback.clean_student_feedback(payload(self.student), {1: 1800.0})
        self.assertEqual(status, 'ok')
        entry = entries[0]
        self.assertEqual(entry['student_id'], self.student.id)
        self.assertEqual([p['comment'] for p in entry['strengths']], ['Con tự nói được câu "I like dogs"'])
        self.assertEqual(entry['stats']['answered'], 5)
        bad = payload(self.student, levels={'participation': 'excellent'}, key='teacher_1')
        self.assertEqual(student_feedback.clean_student_feedback(bad, {1: 1800.0})[1], [])
        thin = payload(self.student, sufficient=False)
        entry = student_feedback.clean_student_feedback(thin, {1: 1800.0})[1][0]
        self.assertEqual((entry['parent_summary'], entry['strengths'], entry['levels']['participation']),
                         ('', [], 'insufficient'))
        self.assertEqual(student_feedback.clean_student_feedback('x', {1: 1800.0}), ('invalid', []))

    def test_official_report_stores_one_row_per_student_with_the_childs_name(self):
        self.review.write({'state': 'failed', 'analysis_started': True, 'error': 'ReadTimeout'})
        self.session.invalidate_recordset()
        row = self.Shadow._queue_official()
        self.advance(row)
        self.worker.jobs[row.job_key].update(state='done', metrics={'wall_seconds': 60},
                                             result={'summary': 'x', 'student_feedback': payload(self.student)})
        seen = []

        def validate(data, *args, **kwargs):
            seen.append(set(data))
            return dict(self.VALUES)
        with patch.object(shadow_module, 'validate_report', side_effect=validate):
            self.advance(row)
        self.assertEqual(seen, [{'summary'}, {'summary'}])        # never part of the Gemini report schema
        report = row.official_review_id
        feedback = report.student_feedback_ids
        self.assertEqual(len(feedback), 1)
        self.assertEqual(report.student_feedback_status, 'ok')
        self.assertFalse(report.student_feedback_note)
        self.assertEqual(feedback.parent_summary, 'One tham gia sôi nổi, con trả lời đủ câu.')
        self.assertEqual(feedback.strengths, '• Con tự nói được câu "I like dogs"')
        self.assertEqual((feedback.level_speaking, feedback.answered, feedback.state), ('needs_work', 5, 'draft'))
        self.assertIn('Phần 1 · 01:00', feedback.evidence_html)
        self.assertIn('trả lời ngay 5 lần', feedback.stats_text)
        self.assertEqual(feedback.session_id, self.session)
        self.assertIn(feedback, self.student.session_feedback_ids)
        self.session.invalidate_recordset()
        self.assertEqual(self.session.ai_student_feedback_ids, feedback)

    def test_a_new_run_replaces_drafts_but_never_an_approved_review(self):
        student_feedback.apply_student_feedback(self.review, *student_feedback.clean_student_feedback(
            payload(self.student), {1: 1800.0}))
        first = self.review.student_feedback_ids
        first.write({'parent_summary': 'Đã sửa tay'})
        first.action_mark_reviewed()
        again = payload(self.student, parent_summary='[student_%s] bản mới.' % self.student.id)
        student_feedback.apply_student_feedback(self.review, *student_feedback.clean_student_feedback(again, {1: 1800.0}))
        self.assertEqual(self.review.student_feedback_ids, first)
        self.assertEqual((first.parent_summary, first.state), ('Đã sửa tay', 'reviewed'))
        first.action_reset_draft()
        student_feedback.apply_student_feedback(self.review, *student_feedback.clean_student_feedback(again, {1: 1800.0}))
        self.assertEqual(self.review.student_feedback_ids.parent_summary, 'One bản mới.')
        other = self.env['edu.student'].create({'name_vi': 'Not In Roster'})
        student_feedback.apply_student_feedback(self.review, *student_feedback.clean_student_feedback(
            payload(other), {1: 1800.0}))
        self.assertNotIn(other, self.review.student_feedback_ids.student_id)

    def test_the_worker_run_button_attaches_feedback_to_the_existing_report(self):
        self.review.write({'state': 'done', 'analysis_started': False, 'error': False})
        self.session.invalidate_recordset()
        self.assertIn('chưa có nhận xét học sinh', self.review.student_feedback_note)
        before = self.review.read(['score_total', 'summary'])
        self.review.action_student_feedback()
        row = self.Shadow.search([('mode', '=', 'highlight')])
        self.assertEqual(row.target_review_id, self.review)
        self.advance(row)
        self.worker.jobs[row.job_key].update(state='done', metrics={'wall_seconds': 60},
                                             result={'summary': 'x', 'highlights': [], 'student_feedback': payload(self.student)})
        with patch.object(shadow_module, 'validate_report', return_value=dict(self.VALUES)):
            self.advance(row)
        self.assertEqual(row.fallback_note, 'none')               # no clip, but the per-student review is attached
        self.review.invalidate_recordset()
        self.assertEqual(self.review.student_feedback_status, 'ok')
        self.assertEqual(len(self.review.student_feedback_ids), 1)
        self.assertEqual(self.review.read(['score_total', 'summary']), before)

    def test_status_note_explains_a_missing_review(self):
        self.review.student_feedback_status = 'quota'
        self.assertIn('hạn mức', self.review.student_feedback_note)
        self.review.student_feedback_status = 'llm_error:gemini_http_500'
        self.assertIn('llm_error:gemini_http_500', self.review.student_feedback_note)

    def test_views_load(self):
        Feedback = self.env['edu.session.student.feedback']
        for vtype in ('form', 'tree', 'search'):
            Feedback.get_view(view_type=vtype)
        Feedback.get_view(self.env.ref('edu_review_shadow.student_feedback_embedded_tree').id, 'tree')
        self.env['edu.session.review'].get_view(view_type='form')
        self.env['edu.session'].get_view(view_type='form')
        self.env['edu.student'].get_view(view_type='form')
        self.assertEqual(self.env.ref('edu_review_shadow.menu_student_feedback').action,
                         self.env.ref('edu_review_shadow.action_student_feedback'))

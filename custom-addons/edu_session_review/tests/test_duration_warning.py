from unittest.mock import patch

from odoo.tests import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestReviewDurationWarning(TransactionCase):
    def setUp(self):
        super().setUp()
        teacher = self.env['edu.teacher'].create({'name': 'DURATION WARNING TEACHER'})
        self.session = self.env['edu.session'].create({
            'date': '2052-01-01', 'teacher_id': teacher.id, 'time_start': 20, 'time_end': 20.5})
        self.review = self.env['edu.session.review'].create({
            'session_id': self.session.id, 'model_name': 'test', 'state': 'done',
            'source_signature': self.session._review_signature(), 'prompt_version': '2.1',
            'roster_snapshot': [], 'planned_minutes': 30, 'sufficient_data': True,
            'total_minutes': 60, 'teaching_minutes': 24 + 59 / 60})

    def test_30_and_60_minute_thresholds_include_exact_boundary(self):
        with patch('odoo.addons.edu_session_review.models.review.requests.request', side_effect=AssertionError('No network')):
            self.assertIn('Dạy dưới 25 phút', self.review.teaching_duration_warning)
            self.assertEqual(self.session.ai_review_duration_warning, self.review.teaching_duration_warning)
            self.review.teaching_minutes = 25
            self.assertFalse(self.review.teaching_duration_warning)
            self.session.time_end = 21
            self.review.write({'planned_minutes': 60, 'teaching_minutes': 49 + 59 / 60})
            self.assertIn('Dạy dưới 50 phút', self.review.teaching_duration_warning)
            self.review.teaching_minutes = 50
            self.assertFalse(self.review.teaching_duration_warning)

    def test_incomplete_stale_and_other_durations_do_not_raise_warning(self):
        self.review.sufficient_data = False
        self.assertFalse(self.review.teaching_duration_warning)
        self.review.write({'sufficient_data': True, 'state': 'processing'})
        self.assertFalse(self.review.teaching_duration_warning)
        self.review.write({'state': 'done', 'source_signature': 'stale'})
        self.assertFalse(self.review.teaching_duration_warning)
        self.session.time_end = 20.75
        self.review.write({'source_signature': self.session._review_signature(), 'planned_minutes': 45})
        self.assertFalse(self.review.teaching_duration_warning)

    def test_list_status_distinguishes_warning_success_stale_and_failure(self):
        status = self.session.ai_review_list_status
        self.assertEqual(status['tone'], 'warning')
        self.assertEqual(status['label'], '24:59 < 25′')
        self.assertIn('cần kiểm tra', status['title'])
        self.review.teaching_minutes = 25
        self.assertEqual(self.session.ai_review_list_status['tone'], 'success')
        self.assertEqual(self.session.ai_review_list_status['label'], 'Đã có')
        self.review.source_signature = 'stale'
        self.assertEqual(self.session.ai_review_list_status['label'], 'Kết quả cũ')
        self.assertNotEqual(self.session.ai_review_list_status['tone'], 'warning')
        self.review.state = 'failed'
        self.assertEqual(self.session.ai_review_list_status['label'], 'Lỗi phân tích')

from unittest.mock import patch

from odoo import fields
from odoo.exceptions import AccessError
from odoo.tests import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestReviewMonitor(TransactionCase):
    def setUp(self):
        super().setUp()
        teacher = self.env['edu.teacher'].create({'name': 'MONITOR TEST TEACHER'})
        self.lesson = self.env['edu.session'].create({'date': '2051-01-01', 'teacher_id': teacher.id})
        self.review = self.env['edu.session.review'].create({
            'session_id': self.lesson.id, 'model_name': 'test-model', 'state': 'processing',
            'part_ids': [fields.Command.create({'number': number,
                'source_url': 'https://drive.google.com/file/d/monitor_test/view', 'file_id': 'monitor_test',
                'total_bytes': total, 'uploaded_bytes': uploaded, 'state': 'upload'})
                for number, total, uploaded in [(1, 100, 100), (2, 300, 0)]]})

    def test_monitor_progress_is_weighted_and_read_only(self):
        with patch('odoo.addons.edu_session_review.models.review.requests.request', side_effect=AssertionError('No network')):
            self.assertEqual(self.review.monitor_part_count, 2)
            self.assertEqual(self.review.monitor_upload_percent, 25)
            self.assertEqual(self.review.teacher_id, self.lesson.teacher_id)
            self.assertEqual(self.review.session_date, self.lesson.date)
            self.assertEqual(self.review.state, 'processing')
            self.assertFalse(self.review.analysis_started)
            self.review.part_ids[1].total_bytes = 0
            self.assertEqual(self.review.monitor_upload_percent, 0)
            self.review.state = 'done'
            self.assertEqual(self.review.monitor_upload_percent, 100)
            self.assertEqual(self.review.monitor_stage, 'complete')

    def test_monitor_keeps_error_stage_and_distinguishes_retry_from_cleanup(self):
        due = fields.Datetime.now()
        self.review.write({'last_stage': 'cleanup', 'last_error_stage': 'inference',
                           'error': 'Temporary error', 'next_attempt': due, 'state': 'failed'})
        self.assertEqual(self.review.monitor_stage, 'inference')
        self.assertFalse(self.review.monitor_retry_at)
        self.review.write({'state': 'processing', 'last_stage': 'upload_chunk'})
        self.assertEqual(self.review.monitor_retry_at, due)
        self.assertEqual(self.review.monitor_stage, 'upload_chunk')
        self.review.error = False
        self.assertFalse(self.review.monitor_retry_at)

    def test_scheduler_wait_is_visible_without_fabricating_an_error(self):
        due = fields.Datetime.now()
        self.review.write({'error': False, 'wait_reason': 'Waiting for inference pacing', 'next_attempt': due})
        self.assertEqual(self.review.monitor_message, 'Waiting for inference pacing')
        self.assertEqual(self.review.monitor_retry_at, due)
        self.assertFalse(self.review.error)

    def test_monitor_menu_and_read_access_stay_manager_only(self):
        staff = self.env['res.users'].with_context(no_reset_password=True).create({
            'name': 'Monitor staff', 'login': 'monitor-staff-test',
            'groups_id': [fields.Command.set([self.env.ref('base.group_user').id,
                                             self.env.ref('edu_gvnn.group_edu_staff').id])]})
        menu = self.env.ref('edu_session_review.menu_review_monitor')
        self.assertEqual(menu.parent_id, self.env.ref('edu_video.menu_video_processing_root'))
        self.assertEqual(menu.parent_id.parent_id, self.env.ref('edu_gvnn.menu_edu_operation_root'))
        self.assertEqual(menu.groups_id, self.env.ref('edu_gvnn.group_edu_manager'))
        with self.assertRaises(AccessError):
            self.review.with_user(staff).read(['monitor_upload_percent'])
        action = self.env.ref('edu_session_review.action_review_monitor')
        self.assertEqual(action.res_model, 'edu.session.review')
        self.assertEqual(self.review.action_refresh_monitor(), {'type': 'ir.actions.client', 'tag': 'reload'})

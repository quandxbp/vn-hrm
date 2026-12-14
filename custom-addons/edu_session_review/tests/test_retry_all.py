from datetime import timedelta
from unittest.mock import patch

from odoo import fields
from odoo.exceptions import AccessError
from odoo.tests import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestRetryAll(TransactionCase):
    def setUp(self):
        super().setUp()
        self.config = self.env.ref('edu_video.config_default').sudo()
        self.config.write({'review_model': 'retry-test-model', 'channel_id': 'retry-channel',
                           'review_cooldown_until': fields.Datetime.now() + timedelta(minutes=20)})
        self.teacher = self.env['edu.teacher'].create({'name': 'RETRY TEST', 'teaching_title': 'mr'})
        self.student = self.env['edu.student'].create({'name_vi': 'RETRY STUDENT', 'name_en': 'Retry'})
        self.week = self.env['edu.week'].create({'number': 99855, 'date_from': '2052-01-01',
                                                'date_to': '2052-01-07'})
        self.serial = 0
        self.network = patch('requests.sessions.Session.request', side_effect=AssertionError('No network in Retry All'))
        self.network.start()
        self.addCleanup(self.network.stop)

    def lesson(self):
        self.serial += 1
        return self.env['edu.session'].create({'teacher_id': self.teacher.id, 'date': '2052-01-02',
            'time_start': 18, 'time_end': 18.5,
            'attendee_ids': [fields.Command.create({'student_id': self.student.id})],
            'google_drive_url': 'https://drive.google.com/file/d/retry_test_%s/view' % self.serial})

    def review(self, **extra):
        lesson = self.lesson()
        values = {'session_id': lesson.id, 'state': 'failed', 'execution_mode': 'sync',
            'model_name': 'old-model', 'prompt_version': '2.1',
            'source_signature': lesson._review_signature(), 'roster_snapshot': lesson._review_roster(),
            'planned_minutes': 30, 'last_error_type': 'HTTP_503', 'last_error_stage': 'inference',
            'error': 'Previous failure', 'attempts': 4, 'night_recovery_count': 2,
            'part_ids': [fields.Command.create({'number': 1, 'source_url': lesson.google_drive_url,
                'file_id': 'retry_test_%s' % self.serial, 'state': 'download'})]}
        values.update(extra)
        return self.env['edu.session.review'].create(values)

    def test_review_retry_keeps_history_and_night_limits_and_is_idempotent(self):
        review = self.review()
        wizard = self.env['edu.retry.all.wizard'].create({'target_model': 'edu.session.review'})
        self.assertIn(review, review._retry_all_plan()[1])
        wizard.action_confirm()
        self.assertEqual(review.state, 'queued')
        self.assertEqual(review.model_name, self.config.review_model)
        self.assertEqual(review.next_attempt, self.config.review_cooldown_until)
        self.assertEqual(review.night_recovery_count, 2)
        self.assertEqual(review.night_history[-1]['attempts'], 4)
        self.assertEqual(review.night_history[-1]['error'], 'Previous failure')
        wizard.action_confirm()
        self.assertEqual(len(review.night_history), 1)
        self.assertFalse(review.analysis_started)

    def test_review_excludes_unknown_saved_results_and_superseded_reports(self):
        unknown = self.review(analysis_started=True, last_error_type='ReadTimeout')
        saved = self.review(provider_response={'candidates': []})
        result = self.review(result_json={'stored': True})
        batch = self.review(execution_mode='batch')
        old = self.review()
        old.copy({'session_id': old.session_id.id, 'state': 'done'})
        eligible = self.env['edu.session.review']._retry_all_plan()[1]
        self.assertFalse(eligible & (unknown | saved | result | batch | old))

    def test_old_review_gets_new_deadline_and_refreshes_expired_files(self):
        review = self.review()
        self.env.cr.execute('UPDATE edu_session_review SET create_date=%s WHERE id=%s',
                            [fields.Datetime.now() - timedelta(days=3), review.id])
        review.invalidate_recordset()
        review.part_ids.write({'state': 'ready', 'gemini_name': 'files/expired',
                               'gemini_uri': 'https://example.invalid/expired', 'total_bytes': 100,
                               'uploaded_bytes': 100})
        self.assertTrue(review._expired())
        review._retry_all_confirm()
        self.assertFalse(review._expired())
        self.assertEqual(review.part_ids.state, 'download')
        self.assertFalse(review.part_ids.gemini_name)
        self.assertEqual(review.part_ids.total_bytes, 0)

    def test_locked_and_changed_source_review_are_skipped(self):
        review = self.review(source_signature='old-signature')
        locked = self.review()
        self.week.write({'is_locked': True})
        eligible = review._retry_all_plan()[1]
        self.assertNotIn(review, eligible)
        self.assertNotIn(locked, eligible)

    def test_video_only_requeues_safe_failed_upload_and_preserves_upload_session(self):
        lesson = self.lesson()
        job = lesson._enqueue_video()
        job.sudo().write({'state': 'failed', 'upload_url': 'https://www.googleapis.com/test-upload',
                         'channel_id': 'retry-channel', 'cache_started_at': fields.Datetime.now()})
        other = self.lesson()._enqueue_video()
        other.sudo().write({'state': 'uncertain'})
        with patch.object(type(job), '_cache_is_expired', return_value=False):
            count, _ = job._retry_all_confirm()
        self.assertGreaterEqual(count, 1)
        self.assertEqual(job.state, 'uploading')
        self.assertEqual(job.upload_url, 'https://www.googleapis.com/test-upload')
        self.assertEqual(other.state, 'uncertain')

    def test_internal_user_cannot_call_bulk_retry_or_wizard(self):
        user = self.env['res.users'].with_context(no_reset_password=True).create({
            'name': 'Retry staff', 'login': 'retry-all-staff',
            'groups_id': [fields.Command.set([self.env.ref('base.group_user').id])]})
        for name in ('edu.video.job', 'edu.session.review'):
            with self.assertRaises(AccessError):
                self.env[name].with_user(user).action_retry_all()

    def test_non_system_manager_can_preview_and_queue_without_private_field_access(self):
        user = self.env['res.users'].with_context(no_reset_password=True).create({
            'name': 'Retry manager', 'login': 'retry-all-manager',
            'groups_id': [fields.Command.set([self.env.ref('edu_gvnn.group_edu_manager').id])]})
        self.assertFalse(user.with_user(user).has_group('base.group_system'))
        review = self.review()
        review.part_ids.write({'state': 'ready', 'gemini_name': 'files/test', 'total_bytes': 100})
        job = self.lesson()._enqueue_video()
        job.sudo().write({'state': 'failed'})
        for record in (job, review):
            action = record.with_user(user).action_retry_all()
            wizard = self.env['edu.retry.all.wizard'].with_user(user).browse(action['res_id'])
            self.assertGreaterEqual(wizard.eligible_count, 1)
            wizard.action_confirm()
            self.assertEqual(record.state, 'queued')

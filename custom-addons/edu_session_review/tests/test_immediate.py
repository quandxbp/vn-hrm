from contextlib import contextmanager
from datetime import datetime, timedelta
from unittest.mock import patch

from odoo import fields
from odoo.exceptions import AccessError, UserError
from odoo.tests import TransactionCase, tagged

from ..models.review import LOCK, ReviewError, ReviewWait, SessionReview
from .test_review import response


@tagged('post_install', '-at_install')
class TestImmediateReview(TransactionCase):
    def setUp(self):
        super().setUp()
        self.now = datetime(2026, 11, 18, 6)  # 13:00 Vietnam, outside night window.
        self.Review = self.env['edu.session.review']
        self.config = self.env.ref('edu_video.config_default').sudo()
        self.config.write({'review_enabled': True, 'review_execution': 'sync', 'review_api_key': 'fake',
            'drive_state': 'connected', 'refresh_token': 'fake', 'review_model': 'gemini-3.8-flash',
            'review_off_peak_only': True, 'review_night_enabled': True,
            'review_cooldown_until': False, 'review_next_inference_at': False,
            'auto_upload': False, 'processing_enabled': False, 'review_auto': False})
        self.config.review_model_catalog = [
            {'id': 'gemini-3.8-flash', 'label': 'Flash'},
            {'id': 'gemini-3.5-flash-lite', 'label': 'Flash Lite'}]
        self.env['ir.config_parameter'].sudo().set_param('database.is_neutralized', 'False')
        self.cron = self.env.ref('edu_session_review.cron_review').sudo()
        self.cron.active = True
        self.teacher = self.env['edu.teacher'].create({'name': 'IMMEDIATE TEACHER'})
        self.serial = 0
        self.session = self.lesson()
        for name, target, kwargs in [
            ('network', 'requests.sessions.Session.request', {'side_effect': AssertionError('No real network')}),
            ('clock', 'odoo.fields.Datetime.now', {'return_value': self.now}),
        ]:
            mocker = patch(target, **kwargs)
            setattr(self, name, mocker.start()); self.addCleanup(mocker.stop)
        mocker = patch.object(type(self.Review), '_checkpoint')
        mocker.start(); self.addCleanup(mocker.stop)
        mocker = patch.object(type(self.cron), '_trigger')
        self.trigger = mocker.start(); self.addCleanup(mocker.stop)

    def lesson(self):
        self.serial += 1
        return self.env['edu.session'].create({'teacher_id': self.teacher.id, 'date': '2057-01-03',
            'time_start': 18, 'time_end': 18.5,
            'google_drive_url': 'https://drive.google.com/file/d/immediate_source_%s/view' % self.serial})

    def wizard(self, session=None, model='gemini-3.8-flash'):
        session = session if session is not None else self.session
        action = session.action_analyze_now()
        wizard = self.env[action['res_model']].browse(action['res_id'])
        wizard.model_name = model
        return wizard

    def request(self, session=None, model='gemini-3.8-flash'):
        action = self.wizard(session, model).action_confirm()
        return self.Review.browse(action['res_id'])

    def ready(self, review):
        review.state = 'analyzing'
        review.part_ids.sudo().write({'state': 'ready', 'total_bytes': 128, 'uploaded_bytes': 128,
            'duration': 1800, 'mime_type': 'video/mp4', 'gemini_name': 'files/immediate123',
            'gemini_uri': 'https://generativelanguage.googleapis.com/v1beta/files/immediate123'})

    @contextmanager
    def worker_scope(self, reviews):
        original = self.Review.search
        def search(records, domain, *args, **kwargs):
            return original([('id', 'in', reviews.ids)] + domain, *args, **kwargs)
        with patch.object(type(self.Review), 'search', search):
            yield

    def test_wizard_requests_only_selected_lesson_and_model_without_network(self):
        other = self.lesson()._queue_ai_review()
        wizard = self.wizard(model='gemini-3.5-flash-lite')
        self.assertEqual(wizard.session_id, self.session)
        review = self.Review.browse(wizard.action_confirm()['res_id'])
        self.assertEqual(review.model_name, 'gemini-3.5-flash-lite')
        self.assertEqual(self.config.review_model, 'gemini-3.8-flash')
        self.assertTrue(self.config.review_off_peak_only)
        self.assertTrue(review.immediate_active)
        self.assertFalse(other.immediate_active)
        self.assertEqual(review.immediate_until, self.now + timedelta(hours=2))
        self.trigger.assert_called_once()
        self.network.assert_not_called()

    def test_reuses_pending_row_and_double_confirmation_is_idempotent(self):
        current = self.session._queue_ai_review()
        current.write({'attempts': 2, 'night_recovery_count': 2, 'night_inference_calls': 1,
            'night_recovery_active': True, 'next_attempt': self.now + timedelta(hours=12)})
        wizard = self.wizard()
        review = self.Review.browse(wizard.action_confirm()['res_id'])
        self.assertEqual(review, current)
        self.assertEqual(review.attempts, 2)
        self.assertEqual(review.night_recovery_count, 2)
        self.assertEqual(review.night_inference_calls, 1)
        self.assertFalse(review.night_recovery_active)
        history = review.night_history
        self.assertEqual(wizard.action_confirm()['res_id'], review.id)
        self.assertEqual(len(self.session.ai_review_ids), 1)
        self.assertEqual(review.night_history, history)
        self.trigger.assert_called_once()

    def test_safe_failed_row_retries_with_history_and_preserves_uploaded_parts(self):
        current = self.session._queue_ai_review()
        self.ready(current)
        current.write({'state': 'failed', 'attempts': 4, 'last_error_type': 'HTTP_503',
            'last_error_stage': 'inference', 'error': 'HTTP 503', 'night_recovery_count': 3})
        review = self.request(model='gemini-3.5-flash-lite')
        self.assertEqual(review, current)
        self.assertEqual(review.state, 'queued')
        self.assertEqual(review.attempts, 0)
        self.assertEqual(review.night_recovery_count, 3)
        self.assertEqual(review.part_ids.total_bytes, 128)
        self.assertEqual(review.night_history[-1]['attempts'], 4)
        self.assertEqual(review.night_history[-1]['error_type'], 'HTTP_503')

    def test_completed_result_opens_without_creating_or_triggering_work(self):
        old = self.session._queue_ai_review()
        wizard = self.wizard()
        old.write({'state': 'done', 'analysis_started': True, 'result_json': {'summary': 'old result'}})
        self.assertEqual(self.session.action_analyze_now()['res_id'], old.id)
        self.assertEqual(wizard.action_confirm()['res_id'], old.id)
        self.assertEqual(old.result_json, {'summary': 'old result'})
        self.assertEqual(old.state, 'done')
        self.assertEqual(len(self.session.ai_review_ids), 1)
        self.trigger.assert_not_called()

    def test_uncertain_or_saved_failed_response_never_gets_replaced(self):
        for values in [dict(analysis_started=True), dict(provider_response={'saved': 'response'})]:
            session = self.lesson()
            old = session._queue_ai_review()
            old.write(dict(values, state='failed', last_error_stage='inference', last_error_type='ReadTimeout'))
            with self.assertRaises(UserError):
                self.request(session)
            self.assertEqual(len(session.ai_review_ids), 1)
            self.assertFalse(old.immediate_until)
        self.network.assert_not_called()

    def test_historical_unknown_attempt_is_preserved_when_viewing_completed_result(self):
        old = self.session._queue_ai_review()
        old.write({'state': 'failed', 'analysis_started': True})
        latest = self.session._queue_ai_review(force=True)
        latest.write({'state': 'done', 'result_json': {'summary': 'latest'}})
        self.assertEqual(self.session.action_analyze_now()['res_id'], latest.id)
        self.assertTrue(old.analysis_started)
        self.assertEqual(len(self.session.ai_review_ids), 2)

    def test_immediate_is_prioritized_and_expiry_does_not_open_other_reports(self):
        other = self.lesson()._queue_ai_review()
        immediate = self.request()
        with self.worker_scope(other | immediate):
            self.assertEqual(self.Review._next_due_review(), immediate)
            self.assertFalse(immediate._night_window_required())
            self.assertTrue(other._night_window_required())
            self.clock.return_value = self.now + timedelta(hours=2, seconds=1)
            self.assertTrue(immediate._night_window_required())
            self.assertEqual(self.Review._next_due_review(), other)

    def test_daytime_step_allows_only_the_selected_report(self):
        other = self.lesson()._queue_ai_review()
        immediate = self.request()
        for review in other | immediate:
            self.ready(review)
        with patch.object(SessionReview, '_step', return_value=True) as step:
            self.assertFalse(other._step())
            step.assert_not_called()
            self.assertTrue(immediate._step())
            step.assert_called_once()
        self.assertGreater(other.next_attempt, self.now)

    @patch('odoo.addons.edu_session_review.models.review.requests.request')
    def test_final_pre_post_guard_handles_reserved_intent_without_global_bypass(self, request):
        immediate = self.request()
        self.ready(immediate)
        immediate.analysis_started = True  # First request intent, not a second submission.
        request.return_value = response({})
        with immediate._gemini('POST', '/v1beta/models/gemini-3.8-flash:generateContent', json={}):
            pass
        request.assert_called_once()
        self.assertEqual(self.config.review_next_inference_at, self.now + timedelta(minutes=2))
        other = self.lesson()._queue_ai_review()
        request.reset_mock()
        with self.assertRaises(ReviewWait):
            other._gemini('POST', '/v1beta/models/gemini-3.8-flash:generateContent', json={})
        request.assert_not_called()

    def test_quota_and_inference_spacing_still_apply(self):
        immediate = self.request()
        self.ready(immediate)
        self.config.review_cooldown_until = self.now + timedelta(minutes=30)
        self.assertFalse(immediate._step())
        self.assertEqual(immediate.next_attempt, self.config.review_cooldown_until)
        self.config.review_cooldown_until = False
        self.config.review_next_inference_at = self.now + timedelta(minutes=2)
        self.assertFalse(immediate._step())
        self.assertEqual(immediate.next_attempt, self.config.review_next_inference_at)
        self.network.assert_not_called()

    def test_error_releases_daytime_exception_and_uses_normal_night_retry(self):
        immediate = self.request()
        retry, due = immediate._retry_schedule(ReviewError('HTTP 503', retry=True, http_status=503), 1, True)
        self.assertTrue(retry)
        self.assertEqual(due, datetime(2026, 11, 18, 17, 30))
        self.assertFalse(immediate.immediate_until)
        self.assertTrue(immediate._night_window_required())
        self.assertEqual(immediate.night_history[-1]['event'], 'immediate_error')

    def test_unknown_inference_is_not_reposted_after_worker_restart(self):
        immediate = self.request()
        self.ready(immediate)
        immediate.analysis_started = True
        with self.assertRaises(UserError):
            immediate._step()
        self.network.assert_not_called()

    def test_expired_provider_files_are_prepared_again_without_inference(self):
        current = self.session._queue_ai_review()
        self.ready(current)
        current.manual_retry_at = self.now - timedelta(hours=21)
        result = self.request()
        self.assertEqual(result, current)
        self.assertEqual(result.part_ids.state, 'download')
        self.assertFalse(result.part_ids.gemini_name)
        self.assertEqual(result.part_ids.uploaded_bytes, 0)
        self.network.assert_not_called()

    def test_source_changed_pending_report_is_not_overwritten(self):
        old = self.session._queue_ai_review()
        self.session.google_drive_url = 'https://drive.google.com/file/d/changed_immediate_source/view'
        with self.assertRaises(UserError):
            self.request()
        self.assertFalse(old.immediate_until)
        self.assertEqual(len(self.session.ai_review_ids), 1)

    def test_source_changed_after_immediate_request_is_not_treated_as_double_click(self):
        old = self.request()
        self.session.google_drive_url = 'https://drive.google.com/file/d/changed_urgent_source/view'
        with self.assertRaises(UserError):
            self.request()
        self.assertEqual(len(self.session.ai_review_ids), 1)
        self.assertNotEqual(old.source_signature, self.session._review_signature())

    def test_live_record_lock_is_respected(self):
        current = self.session._queue_ai_review()
        with self.registry.cursor() as cr:
            cr.execute('SELECT pg_advisory_lock(%s,%s)', [LOCK, current.id])
            try:
                with self.assertRaises(UserError):
                    self.request()
            finally:
                cr.execute('SELECT pg_advisory_unlock(%s,%s)', [LOCK, current.id])
        self.assertFalse(current.immediate_until)

    def test_neutralized_and_paused_worker_are_not_enabled_by_button(self):
        self.env['ir.config_parameter'].sudo().set_param('database.is_neutralized', 'True')
        with self.assertRaises(UserError):
            self.request()
        self.env['ir.config_parameter'].sudo().set_param('database.is_neutralized', 'False')
        self.cron.active = False
        with self.assertRaises(UserError):
            self.request()
        self.assertFalse(self.cron.active)
        self.assertFalse(self.session.ai_review_id)
        self.trigger.assert_not_called()

    def test_cancelled_and_locked_lessons_are_rejected(self):
        self.session.state = 'cancel'
        with self.assertRaises(UserError):
            self.wizard()
        other = self.lesson()
        week = self.env['edu.week'].create({'number': 99542, 'date_from': '2057-01-01', 'date_to': '2057-01-07'})
        other.week_id = week
        week.action_lock()
        with self.assertRaises(UserError):
            self.wizard(other)

    def test_regular_manager_can_request_without_config_or_private_field_access(self):
        user = self.env['res.users'].with_context(no_reset_password=True).create({
            'name': 'Immediate manager', 'login': 'immediate-manager-test',
            'groups_id': [(6, 0, [self.env.ref('edu_gvnn.group_edu_manager').id])]})
        session = self.session.with_user(user)
        action = session.action_analyze_now()
        wizard = self.env[action['res_model']].with_user(user).browse(action['res_id'])
        review = self.Review.browse(wizard.action_confirm()['res_id'])
        self.assertEqual(review.immediate_requested_by, user)
        user.groups_id = [(6, 0, [self.env.ref('base.group_user').id])]
        with self.assertRaises(AccessError):
            session.action_analyze_now()

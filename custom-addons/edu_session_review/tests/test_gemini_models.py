from unittest.mock import patch

import requests

from odoo.exceptions import AccessError, UserError
from odoo.tests import TransactionCase, tagged

from .test_review import response


@tagged('post_install', '-at_install')
class TestGeminiModels(TransactionCase):
    def setUp(self):
        super().setUp()
        self.config = self.env.ref('edu_video.config_default').sudo()
        self.config.write({'review_api_key': 'catalog-test-key', 'review_model': 'gemini-3.8-flash'})
        self.env['ir.config_parameter'].sudo().set_param('database.is_neutralized', 'False')

    def model(self, code, methods=None, **extra):
        return dict(name='models/' + code, displayName=code.upper(),
            supportedGenerationMethods=methods if methods is not None else ['generateContent'], **extra)

    @patch('odoo.addons.edu_session_review.models.gemini_models.requests.get')
    @patch('odoo.addons.edu_session_review.models.review.requests.request')
    def test_paginated_catalog_filters_and_does_not_generate_or_change_queue(self, inference, get):
        tables = ['edu_session_review', 'edu_session_review_part', 'edu_session', 'edu_session_attendee']
        before = {}
        for table in tables:
            self.env.cr.execute('SELECT to_jsonb(t) FROM '+table+' t ORDER BY id')
            before[table] = self.env.cr.fetchall()
        get.side_effect = [response({'models': [
            self.model('gemini-3.8-flash'), self.model('gemini-3.5-flash-lite'),
            self.model('gemini-embedding-001', ['embedContent']),
            self.model('gemini-image-test'), self.model('gemini-tts-test'),
            self.model('gemma-3-test'), {'name': 'models/../../unsafe'}], 'nextPageToken': 'next-safe-page'}),
            response({'models': [self.model('gemini-3.5-flash-lite'), self.model('gemini-test-pro')]})]
        result = self.config.action_refresh_review_models()
        self.assertEqual(result['tag'], 'reload')
        self.assertEqual({m['id'] for m in self.config.review_model_catalog},
            {'gemini-3.8-flash', 'gemini-3.5-flash-lite', 'gemini-test-pro'})
        self.assertEqual(self.config.review_model, 'gemini-3.8-flash')
        self.assertTrue(self.config.review_models_updated_at)
        self.assertFalse(self.config.review_model_missing)
        self.assertEqual(get.call_args_list[1].kwargs['params'], {'pageSize': 1000, 'pageToken': 'next-safe-page'})
        for call in get.call_args_list:
            self.assertEqual(call.args, ('https://generativelanguage.googleapis.com/v1beta/models',))
            self.assertEqual(call.kwargs['headers'], {'x-goog-api-key': 'catalog-test-key'})
            self.assertFalse(call.kwargs['allow_redirects'])
            self.assertNotIn('json', call.kwargs)
        inference.assert_not_called()
        for table in tables:
            self.env.cr.execute('SELECT to_jsonb(t) FROM '+table+' t ORDER BY id')
            self.assertEqual(self.env.cr.fetchall(), before[table])

    @patch('odoo.addons.edu_session_review.models.gemini_models.requests.get')
    def test_rendering_and_switching_model_do_not_call_google(self, get):
        self.config.review_model_catalog = [{'id': 'gemini-test-pro', 'label': 'Test Pro'}]
        choices = dict(self.config._review_model_choices())
        self.assertIn('gemini-3.8-flash', choices)
        self.assertIn('gemini-test-pro', choices)
        self.assertEqual(self.config.review_model_choice, 'gemini-3.8-flash')
        self.config.review_model_choice = 'gemini-test-pro'
        self.assertEqual(self.config.review_model, 'gemini-test-pro')
        get.assert_not_called()

    @patch('odoo.addons.edu_session_review.models.gemini_models.requests.get')
    def test_current_legacy_model_is_retained_if_no_longer_listed(self, get):
        get.return_value = response({'models': [self.model('gemini-test-pro')]})
        self.config.action_refresh_review_models()
        self.assertTrue(self.config.review_model_missing)
        self.assertEqual(self.config.review_model, 'gemini-3.8-flash')
        self.assertIn('gemini-3.8-flash', dict(self.config._review_model_choices()))

    @patch('odoo.addons.edu_session_review.models.gemini_models.requests.get')
    def test_partial_or_malformed_response_preserves_old_catalog(self, get):
        old = [{'id': 'gemini-test-pro', 'label': 'Old list'}]
        self.config.review_model_catalog = old
        for failure in [response({'wrong': []}), response({'models': 'bad'}), response({}, status=403),
                response({}, status=503), requests.ReadTimeout('do not expose key=private-test-key')]:
            get.side_effect = [response({'models': [self.model('gemini-new-model')], 'nextPageToken': 'page-two'}), failure]
            with self.assertRaises(UserError) as error:
                self.config.action_refresh_review_models()
            self.assertNotIn('private-test-key', str(error.exception))
            self.assertEqual(self.config.review_model_catalog, old)
            self.assertFalse(self.config.review_models_updated_at)

    @patch('odoo.addons.edu_session_review.models.gemini_models.requests.get')
    def test_duplicate_pagination_token_is_rejected(self, get):
        get.return_value = response({'models': [self.model('gemini-test-pro')], 'nextPageToken': 'same-page'})
        with self.assertRaises(UserError):
            self.config.action_refresh_review_models()
        self.assertEqual(get.call_count, 2)
        self.assertFalse(self.config.review_model_catalog)

    @patch('odoo.addons.edu_session_review.models.gemini_models.requests.get')
    def test_empty_or_specialized_only_catalog_is_rejected(self, get):
        get.return_value = response({'models': [self.model('gemini-image-test')]})
        with self.assertRaises(UserError):
            self.config.action_refresh_review_models()
        self.assertFalse(self.config.review_model_catalog)

    def test_key_replacement_or_removal_invalidates_catalog_but_keeps_model(self):
        for key in ['new-catalog-test-key', False]:
            self.config.write({'review_model_catalog': [{'id': 'gemini-test-pro', 'label': 'Old key list'}],
                'review_models_updated_at': '2026-11-18 01:00:00'})
            self.config.review_api_key = key
            self.assertFalse(self.config.review_model_catalog)
            self.assertFalse(self.config.review_models_updated_at)
            self.assertEqual(self.config.review_model, 'gemini-3.8-flash')

    @patch('odoo.addons.edu_session_review.models.gemini_models.requests.get')
    def test_neutralized_missing_key_and_nonadmin_never_call_google(self, get):
        self.env['ir.config_parameter'].sudo().set_param('database.is_neutralized', 'True')
        with self.assertRaises(UserError):
            self.config.action_refresh_review_models()
        self.env['ir.config_parameter'].sudo().set_param('database.is_neutralized', 'False')
        self.config.review_api_key = False
        with self.assertRaises(UserError):
            self.config.action_refresh_review_models()
        user = self.env['res.users'].with_context(no_reset_password=True).create({
            'name': 'Catalog manager test', 'login': 'catalog-manager-test',
            'groups_id': [(6, 0, [self.env.ref('edu_gvnn.group_edu_manager').id])]})
        with self.assertRaises(AccessError):
            self.config.with_user(user).action_refresh_review_models()
        get.assert_not_called()

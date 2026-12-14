import json
from datetime import timedelta
from unittest.mock import patch

import requests

from odoo import fields
from odoo.exceptions import AccessError, UserError
from odoo.tests import TransactionCase, tagged

from ..models.review import ReviewError, ReviewPart
from ..models.youtube_source import VIDEOS_API, duration_seconds, youtube_id
from .test_review import report_v2, response

VIDEO = 'abcDEF123_-'
URL = 'https://www.youtube.com/watch?v=' + VIDEO


def metadata(video=VIDEO, privacy='public', upload='processed', duration='PT30M'):
    return {'items': [{'id': video, 'status': {'privacyStatus': privacy, 'uploadStatus': upload},
        'contentDetails': {'duration': duration}}]}


@tagged('post_install', '-at_install')
class TestYouTubeReviewSource(TransactionCase):
    def setUp(self):
        super().setUp()
        self.config = self.env.ref('edu_video.config_default').sudo()
        self.config.write({'review_enabled': True, 'review_api_key': 'fake', 'review_execution': 'sync',
            'review_off_peak_only': False, 'review_auto': False, 'auto_upload': False,
            'processing_enabled': False, 'drive_state': 'connected', 'refresh_token': 'fake',
            'review_cooldown_until': False, 'review_next_inference_at': False})
        teacher = self.env['edu.teacher'].create({'name': 'YOUTUBE SOURCE TEACHER'})
        self.session = self.env['edu.session'].create({'teacher_id': teacher.id, 'date': '2058-01-03',
            'time_start': 18, 'time_end': 18.5,
            'google_drive_url': 'https://drive.google.com/file/d/youtube_source_drive/view',
            'youtube_url': URL})
        self.review = self.session._queue_ai_review()
        self.part = self.review.part_ids
        for name, target, kwargs in [
            ('network', 'requests.sessions.Session.request', {'side_effect': AssertionError('No real network')}),
            ('get', 'requests.get', {'return_value': response(metadata())}),
        ]:
            mocker = patch(target, **kwargs)
            setattr(self, name, mocker.start()); self.addCleanup(mocker.stop)
        mocker = patch.object(type(self.config), '_token', return_value='fake-youtube-token')
        self.token = mocker.start(); self.addCleanup(mocker.stop)
        mocker = patch.object(type(self.review), '_checkpoint')
        mocker.start(); self.addCleanup(mocker.stop)

    def ready(self):
        self.part._metadata()
        self.review.state = 'analyzing'

    def test_url_and_duration_validation(self):
        for url in (URL, 'https://youtu.be/' + VIDEO + '?t=60', 'https://m.youtube.com/shorts/' + VIDEO):
            self.assertEqual(youtube_id(url), VIDEO)
        for url in ('https://youtube.com.evil/watch?v=' + VIDEO, 'https://youtube.com@evil/watch?v=' + VIDEO,
                    'file:///tmp/video', 'https://youtu.be/short', URL + '&v=anotherID_1'):
            self.assertFalse(youtube_id(url))
        self.assertEqual(duration_seconds('PT1H2M3S'), 3723)
        self.assertEqual(duration_seconds('PT30M'), 1800)
        for duration in ('PT0S', 'nonsense', 'PTNaNS', None):
            self.assertEqual(duration_seconds(duration), 0)

    def test_new_queue_opts_in_but_legacy_rows_keep_drive(self):
        self.assertEqual(self.review.source_policy, 'youtube_first')
        legacy = self.env['edu.session.review'].create({'session_id': self.session.id,
            'source_signature': self.review.source_signature, 'model_name': 'gemini-3.8-flash'})
        self.assertEqual(legacy.source_policy, 'drive_only')

    def test_public_processed_video_needs_no_drive_or_gemini_upload(self):
        with patch.object(ReviewPart, '_metadata', side_effect=AssertionError('Drive must not run')):
            self.assertTrue(self.review._step())
        self.assertEqual(self.part.input_source, 'youtube')
        self.assertEqual(self.part.state, 'ready')
        self.assertEqual(self.part.duration, 1800)
        self.assertEqual(self.part.total_bytes, 0)  # Do not invent a file size.
        self.assertFalse(self.part._needs_metadata())
        self.assertFalse(self.part.gemini_name)
        args, kwargs = self.get.call_args
        self.assertEqual(args, (VIDEOS_API,))
        self.assertEqual(kwargs['params']['id'], VIDEO)
        self.assertFalse(kwargs['allow_redirects'])
        self.network.assert_not_called()

    def test_non_public_unready_missing_and_invalid_metadata_fall_back_before_inference(self):
        for data in (metadata(privacy='private'), metadata(privacy='unlisted'), metadata(upload='uploaded'),
                     metadata(upload='failed'), metadata(duration='PT0S'), metadata(video='other_ID123'),
                     {'items': []}, {'items': None}):
            with self.subTest(data=data):
                self.part.write({'youtube_checked': False, 'input_source': 'drive'})
                self.get.return_value = response(data)
                with patch.object(ReviewPart, '_metadata') as drive:
                    self.part._metadata()
                drive.assert_called_once()
                self.assertEqual(self.part.input_source, 'drive')
                self.assertTrue(self.part.source_note)
                self.assertFalse(self.review.analysis_started)

    def test_metadata_connection_and_http_failures_use_drive(self):
        for result, exc in ((response(status=403), None), (response(status=503), None),
                            (None, requests.ConnectTimeout())):
            self.part.youtube_checked = False
            self.get.side_effect = exc
            self.get.return_value = result
            with patch.object(ReviewPart, '_metadata') as drive:
                self.part._metadata()
            drive.assert_called_once()
            self.assertEqual(self.part.input_source, 'drive')

    def test_401_refreshes_youtube_token_once(self):
        self.get.side_effect = [response(status=401), response(metadata())]
        self.part._metadata()
        self.assertEqual(self.part.input_source, 'youtube')
        self.assertEqual(self.get.call_count, 2)
        self.assertTrue(self.token.call_args.kwargs['force'])

    def test_no_matching_youtube_uses_existing_drive_pipeline(self):
        self.session.youtube_url = False
        with patch.object(ReviewPart, '_metadata') as drive:
            self.part._metadata()
        drive.assert_called_once()
        self.get.assert_not_called()

    def test_old_report_does_not_switch_sources(self):
        self.review.source_policy = 'drive_only'
        with patch.object(ReviewPart, '_metadata') as drive:
            self.part._metadata()
        drive.assert_called_once()
        self.get.assert_not_called()

    def test_batch_keeps_existing_file_pipeline(self):
        self.review.execution_mode = 'batch'
        with patch.object(ReviewPart, '_metadata') as drive:
            self.part._metadata()
        drive.assert_called_once()
        self.get.assert_not_called()

    def test_youtube_from_previous_drive_file_is_not_selected(self):
        self.env['edu.video.job'].create({'session_id': self.session.id, 'state': 'done',
            'source_url': 'https://drive.google.com/file/d/old_drive_source/view',
            'file_id': 'old_drive_source', 'video_url': URL})
        with patch.object(ReviewPart, '_metadata') as drive:
            self.part._metadata()
        drive.assert_called_once()
        self.get.assert_not_called()

    def test_manager_can_read_youtube_review_without_access_to_private_file_id(self):
        self.env['edu.video.job'].create({'session_id': self.session.id, 'state': 'done',
            'source_url': self.session.google_drive_url, 'file_id': self.part.file_id, 'video_url': URL})
        self.ready()
        self.review.state = 'done'
        manager = self.env['res.users'].with_context(no_reset_password=True).create({
            'name': 'YouTube Review Manager', 'login': 'youtube-review-manager',
            'groups_id': [fields.Command.set([self.env.ref('edu_gvnn.group_edu_manager').id])]})
        self.review.invalidate_recordset(['source_current'])
        self.get.reset_mock()
        visible = self.review.with_user(manager).read(['source_current'])
        self.assertTrue(visible[0]['source_current'])
        with self.assertRaises(AccessError):
            self.part.with_user(manager).read(['file_id'])
        self.get.assert_not_called()

    def test_mixed_parts_keep_number_and_timestamps(self):
        part = self.env['edu.session.recording.part'].create({'session_id': self.session.id,
            'google_drive_url': 'https://drive.google.com/file/d/extra_source_part/view', 'number': 2})
        self.review.source_signature = self.session._review_signature()
        second = self.env['edu.session.review.part'].create({'review_id': self.review.id, 'number': 2,
            'source_url': part.google_drive_url, 'file_id': 'extra_source_part', 'state': 'ready',
            'duration': 900, 'total_bytes': 128, 'mime_type': 'video/mp4',
            'gemini_name': 'files/mixed123', 'gemini_uri': 'https://generativelanguage.googleapis.com/v1beta/files/mixed123'})
        self.part._metadata()
        data = self.review._analysis_payload()['contents'][0]['parts']
        videos = [p['fileData']['fileUri'] for p in data if 'fileData' in p]
        self.assertEqual(videos, [URL, second.gemini_uri])
        self.assertEqual(self.review._durations(), {1: 1800, 2: 900})

    def test_changed_privacy_falls_back_before_post(self):
        self.ready()
        self.get.return_value = response(metadata(privacy='unlisted'))
        with patch.object(type(self.review), '_gemini') as gemini:
            self.assertTrue(self.review._step())
        self.assertEqual(self.part.input_source, 'drive')
        self.assertEqual(self.part.state, 'download')
        self.assertFalse(self.review.analysis_started)
        gemini.assert_not_called()

    def test_changed_youtube_link_falls_back_before_post(self):
        self.ready()
        self.session.youtube_url = 'https://youtu.be/newVIDEO123'
        self.get.reset_mock()
        self.assertFalse(self.review.source_current)
        with patch.object(type(self.review), '_gemini') as gemini:
            self.assertTrue(self.review._step())
        self.assertEqual(self.part.input_source, 'drive')
        self.get.assert_not_called()
        gemini.assert_not_called()

    def test_unknown_inference_never_changes_source_or_reposts(self):
        self.ready()
        self.review.analysis_started = True
        self.get.reset_mock()
        with patch.object(type(self.review), '_gemini') as gemini, self.assertRaises(UserError):
            self.review._step()
        self.assertEqual(self.part.input_source, 'youtube')
        self.get.assert_not_called()
        gemini.assert_not_called()

    def test_rejected_inference_retains_youtube_and_uses_existing_retry_policy(self):
        self.ready()
        with patch.object(type(self.review), '_gemini', side_effect=ReviewError('503', retry=True, http_status=503)), \
                self.assertRaises(ReviewError):
            self.review._step()
        self.assertFalse(self.review.analysis_started)
        self.assertEqual(self.part.input_source, 'youtube')

    def test_lost_response_never_falls_back_or_reposts(self):
        self.ready()
        # Odoo's assertRaises rolls back a savepoint, including the request
        # intent. Catch directly to inspect the actual worker state on timeout.
        with patch('odoo.addons.edu_session_review.models.review.requests.request',
                   side_effect=requests.ReadTimeout()) as post:
            try:
                self.review._step()
            except ReviewError as exc:
                self.assertTrue(exc.uncertain)
            else:
                self.fail('Expected a lost inference response')
            self.assertEqual(post.call_count, 1)
        self.assertTrue(self.review.analysis_started)
        self.get.reset_mock()
        with patch.object(type(self.review), '_gemini') as gemini, self.assertRaises(UserError):
            self.review._step()
        gemini.assert_not_called()
        self.get.assert_not_called()
        self.assertEqual(self.part.input_source, 'youtube')

    def test_old_youtube_ready_source_does_not_query_files_api(self):
        self.ready()
        self.config.review_off_peak_only = True
        self.review.manual_retry_at = fields.Datetime.now() - timedelta(hours=21)
        self.review.immediate_until = fields.Datetime.now() + timedelta(hours=1)
        with patch.object(type(self.review), '_gemini', side_effect=ReviewError('503', retry=True)) as gemini, \
                self.assertRaises(ReviewError):
            self.review._step()
        self.assertEqual(gemini.call_count, 1)
        self.assertEqual(gemini.call_args.args[:2], ('POST', '/v1beta/models/' + self.review.model_name + ':generateContent'))

    def test_youtube_uses_night_window_and_quota(self):
        self.ready()
        self.config.review_off_peak_only = True
        with patch('odoo.fields.Datetime.now', return_value=fields.Datetime.to_datetime('2026-11-18 06:00:00')), \
                patch.object(type(self.review), '_gemini') as gemini:
            self.assertFalse(self.review._step())
        gemini.assert_not_called()
        self.assertIn('ban đêm', self.review.wait_reason)
        self.config.review_off_peak_only = False
        self.config.review_cooldown_until = fields.Datetime.now() + timedelta(hours=1)
        with patch.object(type(self.review), '_gemini') as gemini:
            self.assertFalse(self.review._step())
        gemini.assert_not_called()

    def test_changed_youtube_invalidates_result_but_added_youtube_keeps_drive_result(self):
        self.ready()
        self.review.write({'state': 'done', 'result_json': {'summary': 'saved'}})
        self.assertTrue(self.review.source_current)
        self.session.youtube_url = 'https://youtu.be/newVIDEO123'
        self.assertFalse(self.review.source_current)
        self.assertEqual(self.session._queue_ai_review(), self.review)
        self.part.input_source = 'drive'
        self.assertTrue(self.review.source_current)

    def test_successful_youtube_analysis_saves_existing_report_and_score(self):
        self.ready()
        self.review.prompt_version = '2.0'
        payload = {'candidates': [{'finishReason': 'STOP', 'content': {
            'parts': [{'text': json.dumps(report_v2())}]}}]}
        with patch.object(type(self.review), '_gemini', return_value=response(payload)) as gemini:
            self.assertTrue(self.review._step())
        self.assertEqual(self.review.state, 'done')
        self.assertTrue(self.review.result_json)
        self.assertTrue(self.review.provider_response)
        self.assertTrue(self.review.score_available)
        self.assertEqual(self.review.total_minutes, 30)
        request = gemini.call_args.kwargs['json']
        self.assertIn({'fileData': {'fileUri': URL, 'mimeType': 'video/mp4'}}, request['contents'][0]['parts'])

    def test_duration_limit_is_enforced_before_inference(self):
        self.get.return_value = response(metadata(duration='PT10H'))
        self.ready()
        with patch.object(type(self.review), '_gemini') as gemini, self.assertRaises(UserError):
            self.review._step()
        gemini.assert_not_called()

    def test_youtube_progress_means_prepared_not_uploaded_bytes(self):
        self.ready()
        self.assertEqual(self.review.monitor_upload_percent, 100)
        self.assertEqual(self.part.uploaded_bytes, 0)
        self.assertFalse(self.review.result_json)

    def test_mixed_progress_includes_youtube_without_inventing_bytes(self):
        self.ready()
        self.env['edu.session.review.part'].create({'review_id': self.review.id, 'number': 2,
            'source_url': 'https://drive.google.com/file/d/mixed_progress_source/view',
            'file_id': 'mixed_progress_source', 'state': 'upload', 'total_bytes': 100, 'uploaded_bytes': 50})
        self.assertEqual(self.review.monitor_upload_percent, 75)

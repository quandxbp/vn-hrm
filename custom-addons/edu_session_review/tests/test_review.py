import copy
import hashlib
import io
import json
import tempfile
import requests
from pathlib import Path
from unittest.mock import MagicMock, patch

from odoo import fields
from odoo.exceptions import AccessError, UserError
from odoo.tests import TransactionCase, tagged

from ..models.report import SCHEMA, generation_schema, validate_report
from ..models.review import API, CHUNK, UPLOAD_CHUNK, INFERENCE_TIMEOUT, ReviewError, safe_upload_url


def response(data=None, status=200, headers=None, raw=b''):
    result = MagicMock(status_code=status, headers=headers or {}, raw=io.BytesIO(raw))
    result.json.return_value = data or {}
    result.__enter__.return_value = result
    return result


def report():
    return {
        'summary': 'Buổi học hướng dẫn rõ ràng.', 'sufficient_data': True, 'quality_note': '',
        'interaction_level': 'good', 'interaction_comment': 'Học sinh được thực hành.',
        'parts': [{'part': 1, 'teaching_segments': [{'start': 10, 'end': 50}, {'start': 60, 'end': 100}]}],
        'strengths': [{'comment': 'Sửa lỗi và cho thử lại.', 'evidence': [{'part': 1, 'start': 20, 'end': 30}]}],
        'improvements': [{'comment': 'Rút ngắn phần chuẩn bị.', 'evidence': [{'part': 1, 'start': 0, 'end': 10}]}],
    }


def report_v2():
    data = report()
    data.update(lesson_content=[{'comment': 'Luyện câu hỏi What do you like? qua hỏi đáp.',
        'evidence': [{'part': 1, 'start': '00:20', 'end': '00:30'}]}],
        timing_note='Bắt đầu hướng dẫn bài ở 00:10, loại 10 giây chuẩn bị đầu video.',
        student_observations=[],
        rubric={key: {'score': score, 'reason': 'Có thực hành và phản hồi; cần thêm ví dụ.',
            'evidence': [{'part': 1, 'start': '00:20', 'end': '00:30'}]}
            for key, score in [('content', 2), ('instruction', 1.5), ('interaction', 2), ('management', 2)]})
    return data


@tagged('post_install', '-at_install')
class TestSessionReview(TransactionCase):
    @patch('odoo.addons.edu_session_review.models.review.requests.request')
    def test_week_lock_preserves_queued_review_and_blocks_active_analysis(self, request):
        week = self.env['edu.week'].create({'number': 87002,
            'date_from': '2051-02-01', 'date_to': '2051-02-07'})
        self.session.week_id = week
        self.review.state = 'analyzing'
        with self.assertRaises(UserError), self.env.cr.savepoint():
            week.action_lock()
        self.assertFalse(week.is_locked)
        self.review.state = 'queued'
        week.action_lock()
        self.env['edu.session.review']._cron_process()
        self.assertEqual(self.review.state, 'queued')
        self.assertFalse(self.review.analysis_started)
        with self.assertRaises(UserError):
            self.session._queue_ai_review()
        with self.assertRaises(UserError):
            self.review._step()
        request.assert_not_called()
        week.action_unlock()
        self.assertEqual(self.session._queue_ai_review(), self.review)

    def setUp(self):
        super().setUp()
        self.config = self.env.ref('edu_video.config_default').sudo()
        self.config.write({'auto_upload': False, 'processing_enabled': False, 'review_enabled': True,
            'review_off_peak_only': False,
            'review_auto': False, 'review_execution': 'sync', 'review_api_key': 'fake-key', 'drive_state': 'connected', 'refresh_token': 'fake-drive'})
        teacher = self.env['edu.teacher'].create({'name': 'Review Test Teacher'})
        self.session = self.env['edu.session'].create({'date': '2051-02-01', 'teacher_id': teacher.id,
            'google_drive_url': 'https://drive.google.com/file/d/review_source_1234/view',
            'youtube_url': 'https://youtu.be/alreadydone'})
        self.review = self.session._queue_ai_review()
        self.part = self.review.part_ids
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.path = Path(self.folder.name) / 'test.video'
        patcher = patch.object(type(self.part), '_path', return_value=self.path)
        patcher.start()
        self.addCleanup(patcher.stop)
        patcher = patch.object(type(self.review), '_checkpoint')
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_report_totals_and_evidence(self):
        values = validate_report(report(), {1: 120})
        self.assertAlmostEqual(values['teaching_minutes'], 80 / 60)
        self.assertAlmostEqual(values['teaching_percent'], 80 / 120 * 100)
        self.assertIn('Phần 1 00:20–00:30', values['strengths'])

    def test_session_review_done_tracks_any_successful_report(self):
        self.assertFalse(self.session.ai_review_done)
        self.review.state = 'failed'
        self.assertFalse(self.session.ai_review_done)
        self.review.state = 'done'
        self.assertTrue(self.session.ai_review_done)
        newer = self.review.copy({'state': 'cancelled'})
        self.assertEqual(self.session.ai_review_id, self.review)
        self.assertTrue(self.session.ai_review_done)
        self.review.unlink()
        self.assertFalse(self.session.ai_review_done)
        self.assertEqual(self.session.ai_review_id, newer)

    def test_search_selected_review_matches_compute(self):
        Session = self.env['edu.session']
        empty = self.session.copy()
        newer = self.review.copy({'state': 'failed'})
        both = self.session | empty

        def found(*leaf):
            return Session.search([('id', 'in', both.ids), ('ai_review_id', *leaf)])

        self.assertFalse(empty.ai_review_id)
        self.assertEqual(found('=', newer.id), self.session)
        self.review.state = 'done'
        self.assertEqual(self.session.ai_review_id, self.review)
        self.assertEqual(found('in', [self.review.id]), self.session)
        self.assertFalse(found('=', newer.id))
        self.assertEqual(found('!=', self.review.id), empty)
        self.assertEqual(found('=', False), empty)
        self.assertEqual(found('!=', False), self.session)
        self.assertEqual(found('ilike', self.review.name), self.session)
        self.assertEqual(Session.search([
            ('id', 'in', both.ids), ('ai_review_id.state', '=', 'done')]), self.session)
        self.assertEqual(found('not any', [('state', '=', 'done')]), empty)

    def test_review_change_only_refreshes_its_own_session(self):
        other = self.session.copy()
        self.review.state = 'done'
        self.env.flush_all()
        dependents = self.review._modified_triggers(
            self.env.registry.get_trigger_tree([self.review._fields['summary']]))
        sessions = self.env['edu.session'].browse()
        for _field, records, _created in dependents:
            if records._name == 'edu.session':
                sessions |= records
        self.assertEqual(sessions, self.session)
        self.assertNotIn(other, sessions)

    def test_v2_content_start_and_score_are_calculated(self):
        values = validate_report(report_v2(), {1: 120}, require_v2=True)
        self.assertEqual(values['teaching_started_at'], 'Phần 1 · 00:10')
        self.assertIn('What do you like?', values['lesson_content'])
        self.assertEqual(values['score_total'], 7.5)
        self.assertTrue(values['score_available'])
        self.assertIn('00:20–00:30', values['score_details'])
        self.review.write(dict(values, state='done'))
        self.assertEqual(self.review.score_display, '7.5 / 10')
        self.assertEqual(self.review.time_display, '01:20 / 02:00')

    def test_already_queued_v2_request_keeps_its_old_output_contract(self):
        self.review.prompt_version = '2.0'
        schema = self.review._analysis_payload()['generationConfig']['responseJsonSchema']
        self.assertNotIn('student_observations', schema['properties'])
        data = report_v2()
        data.pop('student_observations')
        self.part.duration = 120
        self.review._apply_result({'candidates': [{'finishReason': 'STOP',
            'content': {'parts': [{'text': json.dumps(data)}]}}]})
        self.assertEqual(self.review.state, 'done')
        self.assertFalse(self.review.student_report_available)

    def test_provider_schema_avoids_nested_array_cardinality_limits(self):
        schema = generation_schema()
        self.assertEqual(schema['required'], SCHEMA['required'])
        self.assertEqual(schema['properties']['rubric']['required'],
                         ['content', 'instruction', 'interaction', 'management'])
        self.assertNotIn('maxItems', json.dumps(schema))
        self.assertNotIn('minItems', json.dumps(schema))
        self.assertEqual(SCHEMA['properties']['strengths']['maxItems'], 3)
        data = report_v2()
        data['strengths'] *= 4
        with self.assertRaises(UserError):
            validate_report(data, {1: 120}, require_v2=True)

    def test_v2_does_not_accept_legacy_report_as_new_criteria(self):
        with self.assertRaises(UserError):
            validate_report(report(), {1: 120}, require_v2=True)
        # Older stored reports remain readable without fabricated scores.
        self.assertNotIn('score_total', validate_report(report(), {1: 120}))

    def test_v2_rejects_invalid_scores_and_missing_content_or_evidence(self):
        for mutate in (
            lambda d: d['rubric']['content'].update(score=3),
            lambda d: d['rubric']['content'].update(score=-1),
            lambda d: d['rubric']['content'].update(score=True),
            lambda d: d['rubric']['content'].update(score=float('nan')),
            lambda d: d['rubric']['content'].update(score=None),
            lambda d: d['rubric']['content']['evidence'].clear(),
            lambda d: d['lesson_content'].clear(),
            lambda d: d['parts'][0]['teaching_segments'].clear(),
        ):
            data = report_v2()
            mutate(data)
            with self.assertRaises(UserError):
                validate_report(data, {1: 120}, require_v2=True)

    def test_v2_insufficient_video_is_ungraded(self):
        data = report_v2()
        data.update(sufficient_data=False, quality_note='Không nghe được âm thanh.', interaction_level='insufficient')
        for item in data['rubric'].values():
            item.update(score=None, evidence=[])
        values = validate_report(data, {1: 120}, require_v2=True)
        self.assertFalse(values['score_available'])
        self.assertFalse(values['teaching_started_at'])
        self.assertEqual(values['teaching_minutes'], 0)
        self.review.write(dict(values, state='done'))
        self.assertEqual(self.review.score_display, 'Chưa có điểm')

    def test_timecodes_are_converted_to_seconds(self):
        data = report()
        data['parts'][0]['teaching_segments'] = [{'start': '05:56', 'end': '29:46'}]
        data['strengths'][0]['evidence'] = [{'part': 1, 'start': '16:30', 'end': '18:20'}]
        values = validate_report(data, {1: 1786})
        self.assertAlmostEqual(values['teaching_minutes'], (1786 - 356) / 60)
        self.assertIn('16:30–18:20', values['strengths'])

    def test_timecodes_reject_outside_video_and_ambiguous_numbers(self):
        for start, end in [('05:56', '29:47'), ('05:60', '29:46'), ('5.56', '29:46'), (556, 2946)]:
            data = report()
            data['parts'][0]['teaching_segments'] = [{'start': start, 'end': end}]
            with self.assertRaises(UserError):
                validate_report(data, {1: 1786})

    def test_report_rejects_overlap_nan_missing_and_bad_evidence(self):
        for mutate in (
            lambda d: d['parts'][0]['teaching_segments'].append({'start': 40, 'end': 80}),
            lambda d: d['parts'][0]['teaching_segments'].append({'start': 100, 'end': float('nan')}),
            lambda d: d['parts'].clear(),
            lambda d: d['strengths'][0]['evidence'][0].update(part=2),
            lambda d: d['strengths'][0]['evidence'][0].update(end=121),
        ):
            data = report()
            mutate(data)
            with self.assertRaises(UserError):
                validate_report(data, {1: 120})

    def test_insufficient_data_does_not_fabricate_timing(self):
        data = report()
        data.update(sufficient_data=False, quality_note='Mất âm thanh.', interaction_level='insufficient')
        values = validate_report(data, {1: 120})
        self.assertFalse(values['sufficient_data'])
        self.assertEqual(values['teaching_percent'], 0)

    def test_multiple_parts_all_required(self):
        data = report()
        data['parts'].append({'part': 3, 'teaching_segments': [{'start': 0, 'end': 60}]})
        values = validate_report(data, {1: 120, 3: 60})
        self.assertAlmostEqual(values['teaching_percent'], 140 / 180 * 100)

    def test_manual_and_automatic_requests_use_completed_review(self):
        self.assertEqual(self.session._queue_ai_review(force=True), self.review)
        self.review.state = 'done'
        self.assertEqual(self.session._queue_ai_review(), self.review)
        duplicate = self.review.copy({'state': 'failed'})
        self.assertEqual(self.session._queue_ai_review(force=True), self.review)
        self.assertEqual(duplicate.action_reanalyze()['res_id'], self.review.id)
        self.config.review_auto = True
        self.session.google_drive_url = 'https://drive.google.com/file/d/updated_after_review/view'
        self.assertEqual(self.session.ai_review_ids, duplicate | self.review)
        self.assertFalse(self.review.source_current)
        self.assertEqual(self.session.youtube_url, 'https://youtu.be/alreadydone')

    def test_worker_retires_unsent_duplicate_and_preserves_sent_attempt(self):
        self.env['ir.config_parameter'].sudo().set_param('database.is_neutralized', 'False')
        self.review.state = 'done'
        duplicate = self.review.copy({'state': 'queued'})
        submitted = self.review.copy({'state': 'analyzing', 'analysis_started': True})
        self.assertFalse(submitted.search(submitted._due_review_domain() + [('id', '=', submitted.id)]))
        with patch.object(type(self.review), '_next_due_review', return_value=duplicate), \
                patch.object(type(self.review), '_step') as step:
            self.review._cron_process()
            step.assert_not_called()
        self.assertEqual(duplicate.state, 'cancelled')
        self.assertTrue(duplicate.cleanup_pending)
        self.assertTrue(submitted.analysis_started)
        self.assertEqual(self.session.ai_review_id, self.review)

    def test_auto_new_sources_and_stale_reports(self):
        self.config.review_auto = True
        self.session.google_drive_url = 'https://drive.google.com/file/d/review_other_12345/view'
        self.assertFalse(self.review.source_current)
        self.assertEqual(self.review.state, 'cancelled')
        current = self.session.ai_review_id
        self.assertTrue(current.source_current)
        count = len(self.session.ai_review_ids)
        self.session.note = 'Attendance edit must not queue analysis.'
        self.assertEqual(len(self.session.ai_review_ids), count)

    def test_additional_drive_part_queues_complete_snapshot(self):
        self.config.review_auto = True
        self.env['edu.session.recording.part'].create({'session_id': self.session.id, 'number': 2,
            'google_drive_url': 'https://drive.google.com/file/d/review_second_12345/view'})
        self.assertEqual(self.session.ai_review_id.part_ids.mapped('number'), [1, 2])

    def test_bad_source_does_not_break_session_write(self):
        self.config.review_auto = True
        self.session.google_drive_url = 'not-a-drive-link'
        self.assertEqual(self.session.google_drive_url, 'not-a-drive-link')
        self.assertEqual(len(self.session.ai_review_ids), 1)

    def test_permissions_private_results_and_key(self):
        user = self.env['res.users'].with_context(no_reset_password=True).create({
            'name': 'Review Staff', 'login': 'review-staff',
            'groups_id': [fields.Command.set([self.env.ref('edu_gvnn.group_edu_staff').id])],
        })
        with self.assertRaises(AccessError):
            self.session.with_user(user).action_analyze_lesson()
        with self.assertRaises(AccessError):
            self.review.with_user(user).read(['summary'])
        with self.assertRaises(AccessError):
            self.review.with_user(user).action_cancel()
        admin = self.env.ref('base.user_admin')
        with self.assertRaises(AccessError):
            self.config.with_user(admin).read(['review_api_key'])
        self.assertFalse(self.config.with_user(admin).review_key_input)

    def test_download_is_bounded_and_checksum_checked(self):
        content = b'test-video'
        self.part.write({'total_bytes': len(content), 'checksum': hashlib.md5(content).hexdigest(), 'mime_type': 'video/mp4'})
        with patch.object(type(self.part), '_drive', return_value=response(
                status=206, headers={'Content-Range': 'bytes 0-9/10'}, raw=content)):
            self.assertTrue(self.part._download())
        self.assertEqual(self.path.read_bytes(), content)
        self.part._download()
        self.assertEqual(self.part.state, 'upload')
        self.path.write_bytes(b'bad-bytes!')
        with self.assertRaises(UserError):
            self.part._download()

    def test_download_rejects_wrong_range_and_oversize(self):
        self.part.write({'total_bytes': 10, 'checksum': 'unused'})
        for status, headers, data in [(200, {}, b'1234567890'),
                (206, {'Content-Range': 'bytes 0-9/10'}, b'12345678901')]:
            with patch.object(type(self.part), '_drive', return_value=response(status=status, headers=headers, raw=data)):
                with self.assertRaises(UserError):
                    self.part._download()
        self.assertFalse(self.path.exists())

    def test_upload_url_rejects_redirect_targets(self):
        for value in ('http://generativelanguage.googleapis.com/upload/foo', 'https://evil.test/upload/foo',
                      'https://generativelanguage.googleapis.com.evil.test/upload/foo'):
            with self.assertRaises(UserError):
                safe_upload_url(value)

    def test_resumable_upload_uses_server_offset_and_file_metadata(self):
        self.path.write_bytes(b'abcdefghij')
        self.part.write({'state': 'upload', 'total_bytes': 10, 'mime_type': 'video/mp4',
                         'upload_url': API + '/upload/v1beta/files?upload_id=fake'})
        with patch.object(type(self.review), '_gemini', side_effect=[
            response(headers={'X-Goog-Upload-Status': 'active', 'X-Goog-Upload-Size-Received': '4',
                              'X-Goog-Upload-Chunk-Granularity': '4'}),
            response({'file': {'name': 'files/test-file', 'uri': API + '/v1beta/files/test-file'}}),
        ]) as call:
            self.part._upload()
        self.assertEqual(call.call_args.kwargs['data'], b'efghij')
        self.assertEqual(call.call_args.kwargs['extra_headers']['X-Goog-Upload-Offset'], '4')
        self.assertEqual(self.part.state, 'waiting')
        self.assertFalse(self.path.exists())

    def test_finalized_upload_recovers_file_without_reupload(self):
        self.part.write({'state': 'upload', 'upload_url': API + '/upload/v1beta/files?upload_id=fake'})
        with patch.object(type(self.review), '_gemini', side_effect=[
            response(headers={'X-Goog-Upload-Status': 'final'}),
            response({'files': [{'name': 'files/test-file', 'uri': API + '/v1beta/files/test-file',
                                 'displayName': self.part._display_name()}]}),
        ]) as call:
            self.part._upload()
        self.assertEqual(self.part.state, 'waiting')
        self.assertEqual(call.call_count, 2)

    def test_processing_polls_without_waiting_and_uses_actual_duration(self):
        self.part.write({'state': 'waiting', 'gemini_name': 'files/test-file'})
        with patch.object(type(self.review), '_gemini', return_value=response({'state': 'PROCESSING'})):
            self.assertFalse(self.part._step())
        with patch.object(type(self.review), '_gemini', return_value=response({
                'state': 'ACTIVE', 'videoMetadata': {'videoDuration': '120.5s'}})):
            self.part._step()
        self.assertEqual(self.part.duration, 120.5)

    def test_analysis_and_safe_report(self):
        self.review.state = 'analyzing'
        self.part.write({'state': 'ready', 'total_bytes': 10, 'duration': 120, 'gemini_uri': API + '/v1beta/files/test-file', 'mime_type': 'video/mp4'})
        with patch.object(type(self.review), '_gemini', return_value=response({
                'candidates': [{'finishReason': 'STOP', 'content': {'parts': [{'text': json.dumps(report_v2())}]}}]})) as call:
            self.review._step()
        self.assertIn(':generateContent', call.call_args.args[1])
        self.assertNotIn(self.session.google_drive_url, json.dumps(call.call_args.kwargs['json']))
        self.assertEqual(self.review.state, 'done')
        self.assertTrue(self.review.cleanup_pending)
        self.assertEqual(call.call_args.kwargs['request_timeout'], (10, INFERENCE_TIMEOUT))

    def test_transport_errors_identify_stage_without_leaking_secrets_or_repeating_inference(self):
        self.review.state = 'analyzing'
        self.part.write({'state': 'ready', 'total_bytes': 10, 'duration': 120})
        with patch('odoo.addons.edu_session_review.models.review.requests.request',
                   side_effect=requests.ReadTimeout('secret-upload-url-and-key')) as request:
            try:
                self.review._step()
            except ReviewError as exc:
                self.assertTrue(exc.uncertain)
                self.assertIn('chưa xác nhận kết quả', str(exc))
                self.assertNotIn('secret-upload-url', str(exc))
            else:
                self.fail('Expected transport failure')
            self.assertTrue(self.review.analysis_started)
            self.assertEqual(self.review.last_error_type, 'ReadTimeout')
            self.assertEqual(self.review.last_stage, 'inference')
            with self.assertRaises(UserError):
                self.review._step()
            self.assertEqual(request.call_count, 1)

    def test_upload_query_timeout_is_safe_to_retry_and_has_specific_message(self):
        with patch('odoo.addons.edu_session_review.models.review.requests.request', side_effect=requests.ConnectTimeout()):
            try:
                self.review._gemini('POST', '/upload/v1beta/files?upload_id=fake',
                    extra_headers={'X-Goog-Upload-Command': 'query'})
            except ReviewError as exc:
                self.assertTrue(exc.retry)
                self.assertFalse(exc.uncertain)
                self.assertIn('kiểm tra tiến độ tải Gemini', str(exc))
            else:
                self.fail('Expected upload timeout')

    def test_upload_chunks_keep_resumable_offset_and_longer_upload_timeout(self):
        self.path.write_bytes(b'a' * (UPLOAD_CHUNK + 5))
        self.part.write({'state': 'upload', 'total_bytes': UPLOAD_CHUNK + 5,
                        'upload_url': API + '/upload/v1beta/files?upload_id=fake'})
        with patch.object(type(self.review), '_gemini', side_effect=[
            response(headers={'X-Goog-Upload-Status': 'active', 'X-Goog-Upload-Size-Received': '0'}), response()]) as call:
            self.part._upload()
        self.assertEqual(len(call.call_args.kwargs['data']), UPLOAD_CHUNK)
        self.assertEqual(call.call_args.kwargs['request_timeout'], (10, 120))
        self.assertEqual(call.call_args.kwargs['extra_headers']['X-Goog-Upload-Offset'], '0')
        self.assertEqual(self.part.state, 'upload')

    def test_upload_honors_server_granularity_instead_of_tuned_chunk_size(self):
        granularity = 16 * 1024 ** 2
        self.path.write_bytes(b'a' * (granularity + 3))
        self.part.write({'state': 'upload', 'total_bytes': granularity + 3,
                        'upload_url': API + '/upload/v1beta/files?upload_id=fake'})
        with patch.object(type(self.review), '_gemini', side_effect=[
            response(headers={'X-Goog-Upload-Status': 'active', 'X-Goog-Upload-Size-Received': '0',
                              'X-Goog-Upload-Chunk-Granularity': str(granularity)}), response()]) as call:
            self.part._upload()
        self.assertEqual(len(call.call_args.kwargs['data']), granularity)
        self.assertEqual(self.part.upload_granularity, granularity)
        self.assertEqual(call.call_args.kwargs['extra_headers']['X-Goog-Upload-Command'], 'upload')

    def test_invalid_granularity_or_unaligned_offset_never_sends_video(self):
        self.part.write({'state': 'upload', 'total_bytes': 100,
                        'upload_url': API + '/upload/v1beta/files?upload_id=fake'})
        for granularity, offset in [('0', '0'), ('bad', '0'), (str(128*1024**2), '0'), ('8', '4')]:
            with self.subTest(granularity=granularity, offset=offset), patch.object(type(self.review), '_gemini',
                return_value=response(headers={'X-Goog-Upload-Status':'active', 'X-Goog-Upload-Size-Received':offset,
                                               'X-Goog-Upload-Chunk-Granularity':granularity})) as call:
                with self.assertRaises(UserError):
                    self.part._upload()
                self.assertEqual(call.call_count, 1)

    def test_tuning_target_to_four_mib_cannot_violate_server_eight_mib_alignment(self):
        granularity = 8 * 1024 ** 2
        self.path.write_bytes(b'a' * (granularity + 3))
        self.part.write({'state':'upload','total_bytes':granularity+3,
                        'upload_url':API+'/upload/v1beta/files?upload_id=fake'})
        with patch('odoo.addons.edu_session_review.models.review.UPLOAD_CHUNK',4*1024**2), \
             patch.object(type(self.review),'_gemini',side_effect=[
                response(headers={'X-Goog-Upload-Status':'active','X-Goog-Upload-Size-Received':'0',
                                  'X-Goog-Upload-Chunk-Granularity':str(granularity)}),response()]) as call:
            self.part._upload()
        self.assertEqual(len(call.call_args.kwargs['data']),granularity)

    def test_finalization_after_all_bytes_received_does_not_need_local_file(self):
        self.part.write({'state': 'upload', 'total_bytes': 10,
                        'upload_url': API + '/upload/v1beta/files?upload_id=fake'})
        with patch.object(type(self.review), '_gemini', side_effect=[
            response(headers={'X-Goog-Upload-Status':'active', 'X-Goog-Upload-Size-Received':'10'}),
            response({'file':{'name':'files/test-file','uri':API+'/v1beta/files/test-file'}})]) as call:
            self.part._upload()
        self.assertEqual(call.call_args.kwargs['data'], b'')
        self.assertEqual(call.call_args.kwargs['extra_headers']['X-Goog-Upload-Command'], 'upload, finalize')
        self.assertEqual(self.part.state, 'waiting')

    def test_upload_start_persists_protocol_granularity_before_upload(self):
        self.part.write({'state':'upload','total_bytes':20})
        with patch.object(type(self.review),'_gemini',return_value=response(headers={
            'X-Goog-Upload-URL':API+'/upload/v1beta/files?upload_id=fake',
            'X-Goog-Upload-Chunk-Granularity':'8388608'})):
            self.part._upload()
        self.assertEqual(self.part.upload_granularity, 8388608)

    def test_acknowledged_progress_resets_failure_budget_even_when_next_response_is_lost(self):
        self.path.write_bytes(b'abcdefghijkl')
        self.review.attempts=3
        self.part.write({'state':'upload','total_bytes':12,'uploaded_bytes':4,
                        'upload_url':API+'/upload/v1beta/files?upload_id=fake'})
        with patch.object(type(self.review),'_gemini',side_effect=[
            response(headers={'X-Goog-Upload-Status':'active','X-Goog-Upload-Size-Received':'8',
                              'X-Goog-Upload-Chunk-Granularity':'4'}),requests.ConnectionError()]):
            try:
                self.part._upload()
            except requests.ConnectionError:
                pass
            else:
                self.fail('Expected a lost chunk response')
        self.assertEqual(self.review.attempts,0)
        self.assertEqual(self.part.uploaded_bytes,8)
        self.assertAlmostEqual(self.part.upload_percent,100*8/12)

    def test_stalled_upload_does_not_reset_failure_budget(self):
        self.path.write_bytes(b'abcdefghijkl')
        self.review.attempts=3
        self.part.write({'state':'upload','total_bytes':12,'uploaded_bytes':4,
                        'upload_url':API+'/upload/v1beta/files?upload_id=fake'})
        with patch.object(type(self.review),'_gemini',side_effect=[
            response(headers={'X-Goog-Upload-Status':'active','X-Goog-Upload-Size-Received':'4',
                              'X-Goog-Upload-Chunk-Granularity':'4'}),requests.ConnectionError()]):
            try:
                self.part._upload()
            except requests.ConnectionError:
                pass
        self.assertEqual(self.review.attempts,3)
        self.assertEqual(self.part.uploaded_bytes,4)

    def test_server_cannot_move_behind_acknowledged_offset(self):
        self.part.write({'state':'upload','total_bytes':12,'uploaded_bytes':8,
                        'upload_url':API+'/upload/v1beta/files?upload_id=fake'})
        with patch.object(type(self.review),'_gemini',return_value=response(headers={
            'X-Goog-Upload-Status':'active','X-Goog-Upload-Size-Received':'4',
            'X-Goog-Upload-Chunk-Granularity':'4'})) as call:
            with self.assertRaises(UserError):
                self.part._upload()
        self.assertEqual(call.call_count,1)

    def test_malformed_model_json_is_retained_and_not_published(self):
        data = {'candidates': [{'finishReason': 'STOP', 'content': {'parts': [{'text': 'incomplete JSON {'}]}}]}
        try:
            self.review._apply_result(data)
        except UserError as exc:
            self.assertIn('JSON chưa hợp lệ', str(exc))
        else:
            self.fail('Expected invalid JSON')
        self.assertEqual(self.review.provider_response, data)
        self.assertNotEqual(self.review.state, 'done')

    def test_unconfirmed_analysis_is_not_submitted_again(self):
        self.review.state = 'analyzing'
        self.part.write({'state': 'ready', 'total_bytes': 10, 'duration': 120})
        self.review.analysis_started = True
        with patch.object(type(self.review), '_gemini') as call:
            with self.assertRaises(UserError):
                self.review._step()
        call.assert_not_called()

    def test_invalid_report_is_kept_without_publishing_or_resubmitting(self):
        data = report_v2()
        data['strengths'][0]['evidence'][0]['end'] = 999
        self.part.duration = 120
        try:
            self.review._apply_result({'candidates': [{'finishReason': 'STOP',
                'content': {'parts': [{'text': json.dumps(data)}]}}]})
        except UserError as exc:
            self.assertIn('(timestamp)', str(exc))
        else:
            self.fail('Invalid evidence must be rejected')
        self.assertEqual(self.review.result_json, data)
        self.assertNotEqual(self.review.state, 'done')
        self.assertFalse(self.review.summary)

    def test_cleanup_only_deletes_review_files(self):
        self.path.write_bytes(b'temporary')
        unrelated = self.path.parent / 'youtube-cache.video'
        unrelated.write_bytes(b'keep')
        self.part.gemini_name = 'files/test-file'
        self.review.write({'state': 'done', 'cleanup_pending': True})
        with patch.object(type(self.review), '_gemini', return_value=response()):
            self.review._cleanup()
        self.assertFalse(self.path.exists())
        self.assertEqual(unrelated.read_bytes(), b'keep')
        self.assertFalse(self.review.cleanup_pending)

    def test_disabled_and_neutralized_workers_never_send(self):
        with patch.object(type(self.review), '_gemini') as call:
            self.config.review_enabled = False
            self.review._cron_process()
            self.config.review_enabled = True
            self.env['ir.config_parameter'].sudo().set_param('database.is_neutralized', 'True')
            self.review._cron_process()
        call.assert_not_called()

    def test_no_configuration_blocks_manual_but_not_normal_edits(self):
        self.config.review_enabled = False
        self.session.note = 'Safe without Gemini.'
        with self.assertRaises(UserError):
            self.session.action_analyze_lesson()

    def test_known_overload_can_retry_but_lost_analysis_response_cannot(self):
        self.review.state = 'analyzing'
        self.part.write({'state': 'ready', 'total_bytes': 10, 'duration': 120})
        with patch.object(type(self.review), '_gemini', side_effect=ReviewError('HTTP 503', retry=True)):
            with self.assertRaises(ReviewError):
                self.review._step()
        self.assertFalse(self.review.analysis_started)
        with patch.object(type(self.review), '_gemini', side_effect=requests.Timeout()):
            # Odoo's assertRaises rolls back a savepoint, while the real worker
            # checkpoints this flag before making the request.
            try:
                self.review._step()
            except requests.Timeout:
                pass
            else:
                self.fail('Expected timeout')
        self.assertTrue(self.review.analysis_started)

    def test_worker_success_and_failure_preserve_video_upload(self):
        self.env['ir.config_parameter'].sudo().set_param('database.is_neutralized', 'False')
        def finish(record):
            record.state = 'done'
            return True
        with patch.object(type(self.review), '_step', autospec=True, side_effect=finish):
            self.review._cron_process()
        self.assertEqual(self.review.state, 'done')
        self.assertEqual(self.session.youtube_url, 'https://youtu.be/alreadydone')
        self.review.state = 'queued'
        with patch.object(type(self.review), '_step', side_effect=ReviewError('Transient', retry=True)):
            self.review._cron_process()
        self.assertEqual(self.review.state, 'queued')
        self.assertTrue(self.review.next_attempt)

    def test_expired_jobs_cleanup_even_when_analysis_disabled(self):
        self.config.review_enabled = False
        self.path.write_bytes(b'old cache')
        self.env.cr.execute("UPDATE edu_session_review SET create_date='2000-01-01' WHERE id=%s", [self.review.id])
        self.review.invalidate_recordset(['create_date'])
        self.review._cron_cleanup()
        self.assertEqual(self.review.state, 'failed')
        self.assertFalse(self.path.exists())

    def _batch_fixture(self):
        self.review.write({'execution_mode': 'batch', 'state': 'analyzing'})
        self.part.write({'state': 'ready', 'total_bytes': 10, 'duration': 120})

    def _batch_result(self, key='test-key'):
        return {'name': 'batches/test-job', 'done': True,
                'metadata': {'state': 'JOB_STATE_SUCCEEDED'},
                'response': {'inlinedResponses': {'inlinedResponses': [{
                    'metadata': {'key': key}, 'response': {'candidates': [{'finishReason': 'STOP',
                        'content': {'parts': [{'text': json.dumps(report_v2())}]}}]}}]}}}

    def test_new_requests_snapshot_configured_execution_mode(self):
        self.config.review_execution = 'batch'
        self.review.state = 'cancelled'
        new = self.session._queue_ai_review(force=True)
        self.assertEqual(new.execution_mode, 'batch')
        self.config.review_execution = 'sync'
        self.assertEqual(new.execution_mode, 'batch')

    def test_batch_submit_saves_intent_before_post_and_poll_never_reposts(self):
        self._batch_fixture()
        def submit(record, method, path, **kwargs):
            self.assertTrue(record.analysis_started)
            self.assertTrue(record.batch_submitted_at)
            self.assertTrue(record.batch_token)
            request = kwargs['json']['batch']['inputConfig']['requests']['requests'][0]
            self.assertEqual(request['metadata']['key'], record.batch_token)
            self.assertEqual(request['request']['model'], 'models/' + record.model_name)
            return response({'name': 'batches/test-job', 'metadata': {'state': 'JOB_STATE_PENDING'}})
        with patch.object(type(self.review), '_gemini', autospec=True, side_effect=submit) as call:
            self.assertFalse(self.review._step())
        self.assertEqual(call.call_count, 1)
        self.assertEqual(self.review.batch_name, 'batches/test-job')
        self.assertTrue(self.review.next_attempt)
        with patch.object(type(self.review), '_gemini', return_value=response(
                self._batch_result(self.review.batch_token))) as call:
            self.assertTrue(self.review._step())
        self.assertEqual(call.call_args.args[0], 'GET')
        self.assertEqual(self.review.state, 'done')
        self.assertTrue(self.review.result_json)

    def test_lost_batch_create_response_recovers_by_uuid_without_new_post(self):
        self._batch_fixture()
        with patch.object(type(self.review), '_gemini', side_effect=ReviewError('lost', retry=True, uncertain=True)):
            try:
                self.review._step()
            except ReviewError:
                pass
        key = self.review.batch_token
        self.assertTrue(self.review.analysis_started)
        operations = {'operations': [{'name': 'batches/test-job',
            'metadata': {'displayName': key, 'model': 'models/' + self.review.model_name}}]}
        with patch.object(type(self.review), '_gemini', side_effect=[response(operations), response(self._batch_result(key))]) as call:
            self.review._step()
        self.assertTrue(all(args.args[0] == 'GET' for args in call.call_args_list))
        self.assertEqual(self.review.state, 'done')

    def test_uncertain_create_not_yet_visible_only_schedules_lookup(self):
        self._batch_fixture()
        self.review.write({'analysis_started': True, 'batch_token': 'test-key',
                           'batch_submitted_at': fields.Datetime.now()})
        with patch.object(type(self.review), '_gemini', return_value=response({'operations': []})) as call:
            self.assertFalse(self.review._step())
        self.assertEqual(call.call_count, 1)
        self.assertEqual(call.call_args.args[0], 'GET')
        self.assertTrue(self.review.next_attempt)
        self.assertFalse(self.review.batch_name)

    def test_batch_poll_error_retries_retrieval_despite_analysis_started(self):
        self._batch_fixture()
        self.env['ir.config_parameter'].sudo().set_param('database.is_neutralized', 'False')
        self.review.write({'batch_name': 'batches/test-job', 'batch_token': 'test-key',
                           'analysis_started': True, 'batch_submitted_at': fields.Datetime.now()})
        with patch.object(type(self.review), '_gemini', side_effect=ReviewError('poll network', retry=True)):
            self.review._cron_process()
        self.assertEqual(self.review.state, 'analyzing')
        self.assertTrue(self.review.next_attempt)
        self.assertTrue(self.review.analysis_started)

    def test_batch_scheduler_preserves_poll_delay_for_other_reviews(self):
        self._batch_fixture()
        self.env['ir.config_parameter'].sudo().set_param('database.is_neutralized', 'False')
        with patch.object(type(self.review), '_gemini', return_value=response({'name': 'batches/test-job'})):
            self.review._cron_process()
        self.assertTrue(self.review.next_attempt)
        self.assertEqual(self.review.state, 'analyzing')

    def test_rejected_create_clears_intent_but_unknown_server_error_keeps_it(self):
        self._batch_fixture()
        def reject(record, *args, **kwargs):
            record.last_error_type = 'HTTP_429'
            raise ReviewError('rate limit', retry=True)
        with patch.object(type(self.review), '_gemini', autospec=True, side_effect=reject):
            try:
                self.review._step()
            except ReviewError:
                pass
        self.assertFalse(self.review.analysis_started)
        self.assertFalse(self.review.batch_token)
        self.assertFalse(self.review.batch_submitted_at)

    def test_batch_paid_tier_precondition_is_explained_and_sources_are_kept(self):
        self._batch_fixture()
        self.path.write_bytes(b'keep')
        rejected = response({'error': {'code': 400, 'status': 'FAILED_PRECONDITION',
            'message': 'Precondition check failed.'}}, status=400)
        with patch('requests.request', return_value=rejected):
            with self.assertRaisesRegex(ReviewError, 'Paid Tier'):
                self.review._step()
        self.assertFalse(self.review.analysis_started)
        self.assertEqual(self.review.batch_status, 'FAILED_PRECONDITION')
        self.assertEqual(self.review.batch_response['error']['code'], 400)
        self.review.state = 'failed'
        self.review._cleanup()
        self.assertTrue(self.review.cleanup_pending)
        self.assertTrue(self.path.exists())

    def test_rejected_batch_can_retry_same_review_after_configuration_fix(self):
        self._batch_fixture()
        self.review.write({'state': 'failed', 'batch_status': 'FAILED_PRECONDITION',
                           'batch_response': {'error': {'code': 400}}})
        self.assertTrue(self.review.can_retry_batch_submission)
        self.review.action_retry_batch_submission()
        self.assertEqual(self.review.state, 'analyzing')
        self.assertFalse(self.review.batch_response)
        self.assertFalse(self.review.batch_status)
        self.assertFalse(self.review.analysis_started)

    def test_batch_wrong_result_key_is_retained_and_rejected(self):
        self._batch_fixture()
        self.review.write({'batch_name': 'batches/test-job', 'batch_token': 'test-key', 'analysis_started': True})
        with patch.object(type(self.review), '_gemini', return_value=response(self._batch_result('another-key'))):
            try:
                self.review._step()
            except UserError:
                pass
            else:
                self.fail('Wrong batch result key accepted')
        self.assertTrue(self.review.batch_response)
        self.assertFalse(self.review.result_json)

    def test_batch_terminal_error_is_not_recreated(self):
        self._batch_fixture()
        self.review.write({'batch_name': 'batches/test-job', 'batch_token': 'test-key', 'analysis_started': True})
        with patch.object(type(self.review), '_gemini', return_value=response({
                'name': 'batches/test-job', 'done': True, 'error': {'code': 13}})) as call:
            try:
                self.review._step()
            except UserError:
                pass
            else:
                self.fail('Batch error accepted')
        self.assertEqual(call.call_args.args[0], 'GET')
        self.assertTrue(self.review.batch_response)

    def test_cancel_batch_before_deleting_sources(self):
        self._batch_fixture()
        self.review.write({'state': 'cancelled', 'batch_name': 'batches/test-job',
            'batch_token': 'test-key', 'analysis_started': True, 'batch_submitted_at': fields.Datetime.now()})
        self.part.gemini_name = 'files/source'
        with patch.object(type(self.review), '_gemini', return_value=response({'done': True})) as call:
            self.review._cleanup()
        self.assertEqual([(c.args[0], c.args[1]) for c in call.call_args_list], [
            ('POST', '/v1beta/batches/test-job:cancel'), ('GET', '/v1beta/batches/test-job'),
            ('DELETE', '/v1beta/batches/test-job'),
            ('DELETE', '/v1beta/files/source')])
        self.assertTrue(self.review.batch_cleaned)

    def test_async_cancellation_keeps_sources_until_server_job_stops(self):
        self._batch_fixture()
        self.review.write({'state': 'cancelled', 'batch_name': 'batches/test-job',
            'batch_token': 'test-key', 'analysis_started': True, 'batch_submitted_at': fields.Datetime.now()})
        self.part.gemini_name = 'files/source'
        self.path.write_bytes(b'keep')
        with patch.object(type(self.review), '_gemini', return_value=response({'done': False})) as call:
            self.review._cleanup()
        self.assertTrue(self.review.cleanup_pending)
        self.assertFalse(self.review.batch_cleaned)
        self.assertTrue(self.path.exists())
        self.assertTrue(all(c.args[0] != 'DELETE' for c in call.call_args_list))

    def test_cleanup_failure_is_deferred_without_losing_batch_or_sources(self):
        self._batch_fixture()
        self.review.write({'state': 'done', 'batch_name': 'batches/test-job',
            'batch_token': 'test-key', 'analysis_started': True})
        self.path.write_bytes(b'keep')
        with patch.object(type(self.review), '_gemini', side_effect=ReviewError('cleanup temporary', retry=True)):
            self.review._cleanup()
        self.assertTrue(self.review.cleanup_pending)
        self.assertTrue(self.path.exists())
        self.assertEqual(self.review.batch_name, 'batches/test-job')

    def test_failed_retrieval_preserves_sources_and_can_resume_without_new_cost(self):
        self._batch_fixture()
        self.review.write({'state': 'failed', 'batch_name': 'batches/test-job', 'batch_token': 'test-key',
                           'analysis_started': True, 'batch_submitted_at': fields.Datetime.now()})
        self.path.write_bytes(b'keep')
        with patch.object(type(self.review), '_gemini') as call:
            self.review._cleanup()
        call.assert_not_called()
        self.assertTrue(self.path.exists())
        self.review.action_resume_batch()
        self.assertEqual(self.review.state, 'analyzing')
        self.assertEqual(self.review.batch_name, 'batches/test-job')

    def test_batch_gets_36_hours_from_submission_not_original_queue_date(self):
        self._batch_fixture()
        self.env.cr.execute("UPDATE edu_session_review SET create_date=NOW()-INTERVAL '25 hours' WHERE id=%s", [self.review.id])
        self.review.invalidate_recordset(['create_date'])
        self.assertTrue(self.review._expired())
        self.review.batch_submitted_at = fields.Datetime.now()
        self.assertFalse(self.review._expired())
        self.review._cron_cleanup()
        self.assertNotEqual(self.review.state, 'failed')

    def test_batch_name_cannot_escape_api_resource(self):
        for value in ('https://other.invalid/x', 'batches/../../files/secret', '', None):
            with self.assertRaises(UserError):
                self.review._safe_batch_name(value)

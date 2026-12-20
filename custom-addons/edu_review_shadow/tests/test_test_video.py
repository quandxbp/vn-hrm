"""Speaking Test split, step 2: cut by the (fake) worker, published on a fake YouTube. No network, no real upload."""
import re
from unittest.mock import patch

from lxml import etree

from odoo import fields
from odoo.exceptions import UserError, ValidationError
from odoo.tests import tagged

from odoo.addons.edu_video.models.job import TransferError
from odoo.addons.edu_review_shadow.models import test_video as video_module

from .test_shadow import VIDEO, Response
from .test_test_split import SplitBase, segment

UPLOAD = 'https://www.googleapis.com/upload/youtube/v3/videos?upload_id=%s'


class FakeYouTube:
    """Channels, resumable uploads, playlists and playlist items, in memory."""

    def __init__(self):
        self.calls, self.uploads, self.videos, self.playlists, self.items = [], {}, [], {}, []
        self.fail = {}          # (method, url start) -> TransferError to raise once

    def __call__(self, record, service, method, url, **kwargs):
        assert service == 'youtube'
        self.calls.append((method, url.split('?')[0]))
        for (m, start), error in list(self.fail.items()):
            if m == method and url.startswith(start):
                del self.fail[(m, start)]
                raise error
        params = kwargs.get('params') or {}
        if url.endswith('/channels'):
            return Response(200, {'items': [{'id': 'UC-test-channel'}]})
        if method == 'POST' and url.startswith('https://www.googleapis.com/upload/'):
            upload_id = 'u%s' % (len(self.uploads) + 1)
            self.uploads[upload_id] = {'meta': kwargs['json'], 'data': b'',
                                       'size': int(kwargs['headers']['X-Upload-Content-Length'])}
            return Response(200, {}, headers={'Location': UPLOAD % upload_id})
        if method == 'PUT':
            upload = self.uploads[url.rsplit('=', 1)[1]]
            span = kwargs['headers']['Content-Range']
            if not span.startswith('bytes */'):
                start = int(re.match(r'bytes (\d+)-', span).group(1))
                assert start == len(upload['data'])
                upload['data'] += kwargs['data']
            if len(upload['data']) == upload['size']:
                video_id = upload.setdefault('id', 'video%06d' % (len(self.videos) + 1))
                if video_id not in self.videos:
                    self.videos.append(video_id)
                return Response(200, {'id': video_id})
            headers = {'Range': 'bytes=0-%s' % (len(upload['data']) - 1)} if upload['data'] else {}
            return Response(308, {}, headers=headers)
        if url.endswith('/playlists') and method == 'GET':
            return Response(200, {'items': [{'id': pid, 'snippet': {'title': t}} for pid, t in self.playlists.items()]})
        if url.endswith('/playlists'):
            playlist_id = 'PLtest%08d' % (len(self.playlists) + 1)
            self.playlists[playlist_id] = kwargs['json']['snippet']['title']
            return Response(200, {'id': playlist_id})
        if url.endswith('/playlistItems') and method == 'GET':
            return Response(200, {'items': [{'id': i} for i, p, v in self.items
                                            if p == params['playlistId'] and v == params['videoId']]})
        if url.endswith('/playlistItems'):
            snippet = kwargs['json']['snippet']
            self.items.append(('item%s' % len(self.items), snippet['playlistId'], snippet['resourceId']['videoId']))
            return Response(200, {'id': self.items[-1][0]})
        raise AssertionError('unexpected YouTube call %s %s' % (method, url))


@tagged('post_install', '-at_install')
class TestSpeakingTestVideos(SplitBase):
    def setUp(self):
        super().setUp()
        self.youtube = FakeYouTube()
        p = patch.object(type(self.env['edu.video.job']), '_request', autospec=True, side_effect=self.youtube)
        p.start()
        self.addCleanup(p.stop)
        for name in ('commit', 'rollback'):
            p = patch.object(type(self.env.cr), name, lambda cr: None)
            p.start()
            self.addCleanup(p.stop)
        p = patch.object(type(self.env['edu.session.test.video']), '_checkpoint', lambda self: None)
        p.start()
        self.addCleanup(p.stop)
        p = patch.object(video_module, 'CHUNK', 256 * 1024)       # four chunks for the 1 MiB fake video
        p.start()
        self.addCleanup(p.stop)
        self.config = self.env.ref('edu_video.config_default').sudo()
        self.config.write({'state': 'connected', 'drive_state': 'connected', 'channel_id': 'UC-test-channel',
                           'channel_name': 'Kim Test', 'expected_channel_handle': False, 'processing_enabled': True,
                           'refresh_token': 'r', 'youtube_refresh_token': 'r',
                           'youtube_scopes': 'https://www.googleapis.com/auth/youtube.force-ssl'})
        self.env.ref('edu_review_shadow.cron_test_videos').active = True
        self.session.teacher_id.teaching_title = 'mr'
        self.Video = self.env['edu.session.test.video']
        self.anna = self.env['edu.student'].create({'name_vi': 'Nguyen Anna', 'name_en': 'anna'})
        self.ben = self.env['edu.student'].create({'name_vi': 'Tran Ben', 'name_en': 'Ben'})

    def saved(self):
        job = self.ready_preview()
        self.session.test_split_save([segment(1, 1500, 2, 30, student_id=self.ben.id),
                                      segment(1, 60, 1, 600, student_id=self.anna.id)])
        return job

    def cut_done(self, job, failed=()):
        """The worker finishes every cut it was asked for (except `failed` ids)."""
        worker = self.worker.jobs[job.job_key]
        cuts = []
        for cut in worker['spec']['cuts']:
            if cut['id'] in failed:
                cuts.append({'id': cut['id'], 'state': 'failed', 'error': 'cut_failed'})
            else:
                self.worker.cut_files[cut['id']] = VIDEO
                cuts.append({'id': cut['id'], 'state': 'done', 'error': None, 'size': len(VIDEO), 'duration': 540.0})
        worker['state'] = 'done'
        worker['result']['cuts'] = cuts
        self.Video._cron_cuts()

    def publish_all(self, rounds=10):
        for _round in range(rounds):
            self.Video._cron_publish()

    def test_cut_needs_saved_segments_and_one_video_per_student(self):
        job = self.ready_preview()
        with self.assertRaisesRegex(UserError, 'lưu các đoạn'):
            self.session.test_split_cut()
        self.session.test_split_save([segment(1, 60, 1, 600, student_id=self.anna.id),
                                      segment(1, 700, 1, 900, student_id=self.anna.id)])
        with self.assertRaisesRegex(UserError, 'hơn một đoạn'):
            self.session.test_split_cut()
        self.session.test_split_save([segment(1, 60, 1, 600, student_id=self.anna.id),
                                      segment(1, 1500, 2, 30, student_id=self.ben.id)])
        data = self.session.test_split_cut()
        videos = self.Video.search([('session_id', '=', self.session.id)])
        self.assertEqual(videos.mapped('state'), ['cutting', 'cutting'])
        self.assertTrue(all(videos.mapped('cut_sent')))
        sent = self.worker.jobs[job.job_key]['spec']['cuts']
        self.assertEqual([(c['start_part'], c['start'], c['end_part'], c['end']) for c in sent],
                         [(1, 60.0, 1, 600.0), (1, 1500.0, 2, 30.0)])
        self.assertEqual(sorted(c['id'] for c in sent), sorted(videos.mapped('cut_key')))
        self.assertEqual([s['video']['state'] for s in data['segments']], ['cutting', 'cutting'])
        self.assertTrue(data['videos']['pending'])
        self.assertEqual(data['videos']['to_cut'], 0)
        with self.assertRaisesRegex(UserError, 'Mọi đoạn đã được cắt'):
            self.session.test_split_cut()
        self.assertEqual(self.session.read(['student_hours', 'teacher_hours', 'attendee_ids'])[0], self.billing)

    def test_segments_without_a_student_are_cut_as_unknown(self):
        self.ready_preview()
        rows = [segment(1, 60, 1, 600, student_id=self.anna.id), segment(1, 700, 1, 900, heard_name='Hand'),
                segment(1, 1500, 2, 30)]
        self.session.test_split_save(rows)
        self.session.test_split_cut()
        videos = self.Video.search([('session_id', '=', self.session.id)], order='start_part, start_seconds')
        self.assertEqual(len(videos), 3)
        unknown = videos.filtered(lambda v: not v.student_id)
        self.assertEqual(len(unknown), 2)       # two segments without a student are not "the same student twice"
        self.assertEqual(unknown[0]._youtube_title(),
                         'KIMENGLISH - SPEAKING TEST - MR SHADOW TEACHER - Unknown (01/03/2052)')
        self.assertIn('Bài Speaking Test của Unknown', unknown[0]._youtube_description())
        self.assertTrue(unknown[0]._label().startswith('Unknown · '))
        self.session.test_split_save(rows)       # saving the same segments again keeps their cuts
        self.assertEqual(self.Video.search([('session_id', '=', self.session.id)]), videos)
        rows[1]['student_id'] = self.ben.id      # picking the student later drops the Unknown cut of that segment
        self.session.test_split_save(rows)
        self.assertEqual(len(self.Video.search([('session_id', '=', self.session.id)])), 2)

    def test_cut_results_and_retry(self):
        job = self.saved()
        self.worker.jobs[job.job_key]['state'] = 'running'          # the worker is busy with the proposal
        self.session.test_split_cut()
        videos = self.Video.search([('session_id', '=', self.session.id)])
        self.assertFalse(any(videos.mapped('cut_sent')))            # left for the cron
        self.worker.jobs[job.job_key]['state'] = 'done'
        self.Video._cron_cuts()
        self.assertTrue(all(videos.mapped('cut_sent')))
        anna = videos.filtered(lambda v: v.student_id == self.anna)
        self.cut_done(job, failed={anna.cut_key})
        self.assertEqual(anna.state, 'failed')
        ben = videos - anna
        self.assertEqual((ben.state, ben.cut_size, ben.cut_duration), ('cut', len(VIDEO), 540.0))
        data = self.session.test_split_data()
        self.assertEqual((data['videos']['to_cut'], data['videos']['to_publish']), (1, 1))
        rows = {s['student_id']: s['video'] for s in data['segments']}
        self.assertEqual(rows[self.ben.id]['cut_url'], '/edu-test-split/cut/%s' % ben.id)
        self.assertTrue(rows[self.anna.id]['can_retry'])
        self.session.test_split_video_action(anna.id, 'retry')
        self.assertEqual((anna.state, anna.cut_sent), ('cutting', False))
        self.Video._cron_cuts()
        self.cut_done(job)
        self.assertEqual(anna.state, 'cut')

    def test_publish_in_order_into_one_playlist_and_lock_the_segments(self):
        job = self.saved()
        self.session.test_split_cut()
        self.cut_done(job)
        with self.assertRaisesRegex(UserError, 'chưa được bật'):
            self.env.ref('edu_review_shadow.cron_test_videos').active = False
            self.session.test_split_publish()
        self.env.ref('edu_review_shadow.cron_test_videos').active = True
        self.session.test_split_publish()
        self.assertFalse(self.session.test_playlist_url)
        videos = self.Video.search([('session_id', '=', self.session.id)])
        self.assertEqual(videos.mapped('state'), ['queued', 'queued'])
        anna, ben = videos
        self.assertEqual(anna.title, 'KIMENGLISH - SPEAKING TEST - MR SHADOW TEACHER - Anna (01/03/2052)')
        self.assertIn('Speaking Test của Anna', anna.description)
        # Published segments keep their marks and student.
        with self.assertRaisesRegex(ValidationError, 'đã đăng hoặc đang đăng'):
            self.session.test_split_save([segment(1, 60, 1, 600, student_id=self.anna.id)])
        with self.assertRaisesRegex(ValidationError, 'đã đăng hoặc đang đăng'):
            self.session.test_split_save([segment(1, 61, 1, 600, student_id=self.anna.id),
                                          segment(1, 1500, 2, 30, student_id=self.ben.id)])
        self.publish_all()
        self.assertEqual(videos.mapped('state'), ['done', 'done'])
        self.assertEqual(videos.mapped('playlist_state'), ['done', 'done'])
        self.assertEqual(videos.mapped('video_url'), ['https://youtu.be/video000001', 'https://youtu.be/video000002'])
        self.assertEqual([u['data'] for u in self.youtube.uploads.values()], [VIDEO, VIDEO])
        first = self.youtube.uploads['u1']['meta']
        self.assertEqual((first['snippet']['title'], first['status']['privacyStatus']), (anna.title, 'public'))
        self.assertEqual(list(self.youtube.playlists.values()),
                         ['KIMENGLISH - SPEAKING TEST - MR SHADOW TEACHER - 01/03/2052'])
        self.assertEqual([v for _i, _p, v in self.youtube.items], ['video000001', 'video000002'])
        self.assertFalse(anna._path().exists())
        data = self.session.test_split_data()
        self.assertEqual(data['videos']['playlist_url'], 'https://www.youtube.com/playlist?list=PLtest00000001')
        self.assertEqual(self.session.test_playlist_url, data['videos']['playlist_url'])
        self.assertTrue(all(s['video']['locked'] for s in data['segments']))
        # The same list (another heard name) still saves; the videos stay linked.
        self.session.test_split_save([segment(1, 60, 1, 600, student_id=self.anna.id, heard_name='Anna'),
                                      segment(1, 1500, 2, 30, student_id=self.ben.id)])
        self.assertEqual(len(self.Video.search([('session_id', '=', self.session.id)])), 2)
        self.assertEqual(self.session.read(['student_hours', 'teacher_hours', 'attendee_ids'])[0], self.billing)

    def test_playlist_is_saved_on_a_session_with_closed_payroll(self):
        """20/12/2026: session 860 was published, but its closed payroll refused the playlist id."""
        job = self.saved()
        self.session.test_split_cut()
        self.cut_done(job)
        self.session.with_context(edu_payroll_internal=True).write({'paid': True})
        before = self.session.read(['student_hours', 'teacher_hours', 'teacher_rate', 'attendee_ids', 'paid', 'state'])
        self.session.test_split_publish()
        self.publish_all()
        videos = self.Video.search([('session_id', '=', self.session.id)])
        self.assertEqual(videos.mapped('playlist_state'), ['done', 'done'])
        self.assertEqual(len(self.youtube.playlists), 1)
        self.assertEqual(self.session.test_playlist_id, 'PLtest00000001')
        self.assertEqual(self.session.read(['student_hours', 'teacher_hours', 'teacher_rate', 'attendee_ids', 'paid',
                                            'state']), before)
        with self.assertRaisesRegex(UserError, 'kỳ lương đã chốt'):
            self.session.write({'teacher_hours': 9})
        # As on 860: the playlist exists on the channel, its id was never saved. Thử lại reuses it, uploads nothing.
        self.session.with_context(edu_payroll_internal=True).write(
            {'test_playlist_id': False, 'test_playlist_title': False})
        self.youtube.items.clear()
        videos.write({'playlist_state': 'failed', 'playlist_item_id': False, 'error': 'x', 'attempts': 1})
        for video in videos:
            video.action_retry()
        self.publish_all()
        self.assertEqual(videos.mapped('playlist_state'), ['done', 'done'])
        self.assertEqual((len(self.youtube.playlists), len(self.youtube.uploads), len(self.youtube.items)), (1, 2, 2))

    def test_playlist_is_saved_in_a_locked_week(self):
        job = self.saved()
        self.session.test_split_cut()
        self.cut_done(job)
        self.session.test_split_publish()
        week = self.env['edu.week'].create({'number': 99182, 'date_from': '2052-02-26', 'date_to': '2052-03-03'})
        self.session.week_id = week
        self.session.with_context(edu_payroll_internal=True).write({'paid': True})
        week.action_lock()
        self.assertTrue(self.session.week_locked)
        before = self.session.read(['student_hours', 'teacher_hours', 'teacher_rate', 'attendee_ids', 'paid', 'state'])
        self.publish_all()
        videos = self.Video.search([('session_id', '=', self.session.id)])
        self.assertEqual(videos.mapped('playlist_state'), ['done', 'done'])
        self.env.flush_all()
        self.session.invalidate_recordset()
        self.assertEqual(self.session.test_playlist_id, 'PLtest00000001')
        self.assertEqual(self.session.read(['student_hours', 'teacher_hours', 'teacher_rate', 'attendee_ids', 'paid',
                                            'state']), before)
        # Every other way to write the session is still refused, these two fields included.
        for session in (self.session, self.session.sudo().with_context(edu_payroll_internal=True)):
            for vals in ({'teacher_hours': 9}, {'test_playlist_id': 'PLother0000001'}):
                with self.assertRaises(UserError), self.env.cr.savepoint():
                    session.write(vals)

    def test_playlist_link_is_in_the_video_tab_for_managers_and_staff(self):
        def form(group):
            user = self.env['res.users'].create({'name': group, 'login': 'playlist-' + group, 'groups_id': [
                fields.Command.set([self.env.ref('base.group_user').id, self.env.ref('edu_gvnn.' + group).id])]})
            session = self.env['edu.session'].with_user(user).browse(self.session.id)
            self.assertEqual(session.read(['test_playlist_url'])[0]['test_playlist_url'],
                             'https://www.youtube.com/playlist?list=PLtest00000001')
            arch = session.get_view(self.env.ref('edu_gvnn.view_edu_session_form').id, 'form')['arch']
            return etree.fromstring(arch).xpath('//page[@name="session_videos"]')[0]
        self.session.test_playlist_id = 'PLtest00000001'
        for group in ('group_edu_manager', 'group_edu_staff'):
            page = form(group)
            link, = page.xpath('.//field[@name="test_playlist_url"]')
            self.assertEqual(link.get('widget'), 'url')
            self.assertEqual(link.xpath('ancestor::section')[0].get('invisible'), 'not test_playlist_url')
            # Playlist, links, then the upload history that only managers may read.
            names = [f.get('name') for f in page.xpath('.//section//field[not(ancestor::tree)]')]
            self.assertEqual(names, ['test_playlist_url', 'google_drive_url', 'youtube_url', 'recording_part_ids']
                             + (['video_job_ids'] if group == 'group_edu_manager' else []))

    def test_changed_segment_drops_its_unpublished_cut(self):
        job = self.saved()
        self.session.test_split_cut()
        self.cut_done(job)
        self.session.test_split_save([segment(1, 62, 1, 600, student_id=self.anna.id),
                                      segment(1, 1500, 2, 30, student_id=self.ben.id)])
        videos = self.Video.search([('session_id', '=', self.session.id)])
        self.assertEqual(videos.student_id, self.ben)
        self.assertEqual(self.session.test_split_data()['videos']['to_cut'], 1)

    def test_lost_upload_session_needs_a_manager_check(self):
        job = self.saved()
        self.session.test_split_cut()
        self.cut_done(job)
        self.session.test_split_publish()
        self.youtube.fail[('PUT', 'https://www.googleapis.com/upload/')] = TransferError('gone', status=404)
        self.Video._cron_publish()
        anna = self.Video.search([('session_id', '=', self.session.id)], limit=1)
        self.assertEqual(anna.state, 'uncertain')
        self.assertIn('Kiểm tra kênh YouTube', anna.error)
        self.Video._cron_publish()
        self.assertEqual(len(self.youtube.uploads), 2)        # Ben goes on; Anna waits for the manager
        self.session.test_split_video_action(anna.id, 'restart')
        self.assertEqual((anna.state, anna.sudo().upload_url), ('queued', False))
        self.publish_all()
        self.assertEqual(anna.state, 'done')

    def test_quota_waits_for_the_next_day(self):
        job = self.saved()
        self.session.test_split_cut()
        self.cut_done(job)
        self.session.test_split_publish()
        self.youtube.fail[('POST', 'https://www.googleapis.com/upload/')] = TransferError(
            'quota', status=403, reason='uploadLimitExceeded')
        self.Video._cron_publish()
        videos = self.Video.search([('session_id', '=', self.session.id)])
        self.assertEqual(videos.mapped('state'), ['uploading', 'queued'])
        self.assertEqual(videos[0].error, 'quota')
        self.assertGreater(videos[0].next_attempt, videos[0].write_date)
        self.assertIn('hạn mức', self.session.test_split_data()['segments'][0]['video']['status'])
        self.Video._cron_publish()
        self.assertEqual(len(self.youtube.uploads), 0)          # nothing is tried before the quota is back

    def test_new_playlist_not_known_yet_is_tried_again(self):
        """20/12/2026: the first video of session 986 got playlistNotFound right after the playlist was created."""
        job = self.saved()
        self.session.test_split_cut()
        self.cut_done(job)
        self.session.test_split_publish()
        items = ('GET', 'https://www.googleapis.com/youtube/v3/playlistItems')

        def missing():
            self.youtube.fail[items] = TransferError('404', status=404, reason='playlistNotFound')
        missing()
        self.publish_all()
        first, second = self.Video.search([('session_id', '=', self.session.id)])
        self.assertEqual((first.state, first.playlist_state, first.attempts), ('done', 'pending', 1))
        self.assertTrue(first.next_attempt)
        self.assertEqual(second.playlist_state, 'done')
        first.next_attempt = False
        self.publish_all()
        self.assertEqual((first.playlist_state, first.error, first.attempts), ('done', False, 0))
        self.assertEqual((len(self.youtube.playlists), len(self.youtube.uploads), len(self.youtube.items)), (1, 2, 2))
        # A playlist deleted on YouTube stops after a few tries and waits for the manager.
        first.write({'playlist_state': 'pending'})
        for _try in range(4):
            self.assertEqual(first.playlist_state, 'pending')
            missing()
            first.next_attempt = False
            self.Video._cron_publish()
        self.assertEqual((first.state, first.playlist_state), ('done', 'failed'))

    def test_publish_needs_the_youtube_connection_and_background_processing(self):
        job = self.saved()
        self.session.test_split_cut()
        self.cut_done(job)
        self.config.processing_enabled = False
        with self.assertRaisesRegex(UserError, 'Xử lý video nền'):
            self.session.test_split_publish()
        self.config.processing_enabled = True
        self.config.youtube_scopes = 'https://www.googleapis.com/auth/youtube.upload'
        with self.assertRaisesRegex(UserError, 'playlist'):
            self.session.test_split_publish()
        self.config.youtube_scopes = 'https://www.googleapis.com/auth/youtube.force-ssl'
        self.session.test_split_publish()
        self.config.processing_enabled = False                  # paused (deploy): nothing is sent
        self.Video._cron_publish()
        self.assertFalse(self.youtube.calls)

    def test_expired_preview_fails_the_cut(self):
        job = self.saved()
        self.worker.jobs[job.job_key]['state'] = 'running'
        self.session.test_split_cut()
        job.expires_at = job.expires_at.replace(year=2000)
        self.Video._cron_cuts()
        self.assertEqual(set(self.Video.search([('session_id', '=', self.session.id)]).mapped('state')), {'failed'})

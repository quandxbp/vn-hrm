from datetime import timedelta
from unittest.mock import patch

from odoo import Command, fields
from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.tests import Form, HttpCase, tagged

from odoo.addons.edu_review_shadow.models import shadow as shadow_module

from .test_shadow import VIDEO, Response, ShadowBase

PART2 = 'https://drive.google.com/file/d/2AbCdEfGhIjKlMnOpQrStUvWxYz012345/view'


class ClipBase(ShadowBase):
    def setUp(self):
        super().setUp()
        self.env.user.groups_id |= self.env.ref('edu_gvnn.group_edu_manager')
        self.env.ref('edu_review_shadow.cron_clips').active = True
        self.env['edu.session.recording.part'].create({
            'session_id': self.session.id, 'number': 2, 'google_drive_url': PART2,
            'youtube_url': 'https://youtu.be/AbCdEfGhIjK'})
        self.review.write({
            'source_signature': self.session._review_signature(), 'highlight_count': 2, 'highlight_json': [
                {'part': 1, 'start': '22:44', 'end': '24:45', 'reason': 'Hỏi đáp tốt'},
                {'part': 2, 'start': '25:50', 'end': '26:50', 'reason': 'Luyện nói'}]})
        self.Job = self.env['edu.session.clip.job']

    def wizard(self):
        action = self.session.action_create_highlight_video()
        return self.env[action['res_model']].browse(action['res_id'])

    def step(self, job):
        import time
        job._advance(time.monotonic() + 600)

    def finish(self, job, *failed, expires=None):
        expires = expires or fields.Datetime.now() + timedelta(days=30)
        self.worker.jobs[job.job_key].update(state='done', result={'expires': expires.timestamp(), 'clips': [
            {'id': c.sequence, 'state': 'failed', 'error': 'cut_failed'} if c.sequence in failed else
            {'id': c.sequence, 'state': 'done', 'error': None, 'size': 30 * 2 ** 20, 'duration': 60.0}
            for c in job.clip_ids]})


@tagged('post_install', '-at_install')
class TestHighlightVideo(ClipBase):
    def test_both_clips_are_sent_cut_and_listed(self):
        before = self.review.read(['score_total', 'highlight_json', 'state'])
        wizard = self.wizard()
        self.assertEqual(wizard.line_ids.mapped('length'), ['2 phút 01 giây', '1 phút 00 giây'])
        self.assertEqual(wizard.line_ids.mapped('preview_url'),
                         [False, 'https://www.youtube.com/watch?v=AbCdEfGhIjK&t=1550s'])
        wizard.action_confirm()
        job = self.Job.search([('session_id', '=', self.session.id)])
        self.assertEqual(self.session.highlight_video_ids.mapped('status'), ['Đang chờ gửi video'] * 2)
        self.assertTrue(self.session.highlight_video_pending)
        self.assertTrue(self.review.highlight_video_pending)
        self.step(job)
        sent = self.worker.jobs[job.job_key]
        self.assertEqual(sent['spec']['clips'], [{'id': 1, 'part': 1, 'start': 1364, 'end': 1485},
                                                 {'id': 2, 'part': 2, 'start': 1550, 'end': 1610}])
        self.assertEqual(sent['data'], {1: VIDEO, 2: VIDEO})
        self.assertTrue(all(path.startswith('/v1/clips/') for _method, path in self.worker.calls))
        self.assertEqual(job.state, 'waiting')
        self.step(job)                                     # still cutting
        self.assertEqual(job.state, 'waiting')
        self.finish(job, 2)
        self.step(job)
        good, bad = job.clip_ids
        self.session.invalidate_recordset(['highlight_video_pending'])
        self.assertFalse(self.session.highlight_video_pending)    # the form stops refreshing itself
        self.assertEqual((good.status, good.downloadable), ('Xong · 30 MB', True))
        self.assertEqual((bad.status, bad.retryable), ('Lỗi: không cắt được video', True))
        self.assertEqual(good._file_name(), 'highlight-2052-03-01-phan1-2244-2445.mp4')
        self.assertEqual(self.review.read(['score_total', 'highlight_json', 'state']), before)
        self.assertFalse(self.env['edu.session.review.shadow'].search([('mode', '=', 'highlight')]))
        bad.action_retry()                                 # only the failed clip is cut again
        again = self.Job.search([('session_id', '=', self.session.id)]) - job
        self.assertEqual(again.clip_ids.mapped('start_seconds'), [1550])

    def test_only_the_needed_part_is_sent_with_the_edited_time(self):
        wizard = self.wizard()
        with Form(wizard) as form:
            with form.line_ids.edit(0) as line:
                line.selected = False
            with form.line_ids.edit(1) as line:
                line.start = '25:55'
                self.assertEqual(line.length, '55 giây')
        wizard.action_confirm()
        job = self.Job.search([('session_id', '=', self.session.id)])
        self.step(job)
        spec = self.worker.jobs[job.job_key]['spec']
        self.assertEqual([p['number'] for p in spec['parts']], [2])
        self.assertEqual(spec['clips'], [{'id': 1, 'part': 2, 'start': 1555, 'end': 1610}])
        self.assertEqual(self.review.highlight_json[1]['start'], '25:50')

    def test_same_clip_is_not_cut_twice_until_it_expires(self):
        self.wizard().action_confirm()
        self.wizard().action_confirm()
        job = self.Job.search([('session_id', '=', self.session.id)])
        self.assertEqual(len(job), 1)
        self.step(job)
        self.finish(job)
        self.step(job)
        self.wizard().action_confirm()
        self.assertEqual(self.Job.search_count([('session_id', '=', self.session.id)]), 1)
        job.expires_at = fields.Datetime.now() - timedelta(minutes=1)
        self.assertEqual(job.clip_ids.mapped('status'), ['Đã hết hạn, video đã được xóa'] * 2)
        with self.assertRaises(UserError):
            job.clip_ids[0].action_download()
        self.wizard().action_confirm()
        self.assertEqual(self.Job.search_count([('session_id', '=', self.session.id)]), 2)

    def test_times_are_checked(self):
        for start, end in (('22:44', '22:46'), ('22:44', '33:00'), ('24:45', '22:44'), ('22.44', '24:45'), ('22:75', '24:45')):
            wizard = self.wizard()
            wizard.line_ids[0].write({'start': start, 'end': end})
            with self.subTest(start=start, end=end), self.assertRaises(ValidationError):
                wizard.action_confirm()
        self.env['edu.session.review.part'].create({'review_id': self.review.id, 'number': 1, 'duration': 1400,
                                                    'source_url': 'x', 'file_id': 'x'})
        with self.assertRaises(ValidationError):           # 24:45 is after the end of part 1 (23:20)
            self.wizard().action_confirm()
        wizard = self.wizard()
        wizard.line_ids.selected = False
        with self.assertRaises(UserError):
            wizard.action_confirm()
        self.assertFalse(self.Job.search([('session_id', '=', self.session.id)]))

    def test_changed_drive_link_missing_highlights_and_switched_off_cron(self):
        wizard = self.wizard()
        self.env.ref('edu_review_shadow.cron_clips').active = False
        with self.assertRaises(UserError):
            wizard.action_confirm()
        self.env.ref('edu_review_shadow.cron_clips').active = True
        wizard.action_confirm()
        job = self.Job.search([('session_id', '=', self.session.id)])
        self.session.google_drive_url = 'https://drive.google.com/file/d/1ZyXwVuTsRqPoNmLkJiHgFeDcBa98765/view'
        self.step(job)
        self.assertEqual(job.clip_ids.mapped('status'), ['Lỗi: link Drive đã thay đổi'] * 2)
        self.assertFalse(self.worker.calls)
        for action in (self.session.action_create_highlight_video, wizard.action_confirm, job.clip_ids[0].action_retry):
            with self.assertRaises(UserError):
                action()
        self.review.write({'source_signature': self.session._review_signature(), 'highlight_json': False})
        with self.assertRaises(UserError):
            self.review.action_create_highlight_video()

    def test_lost_answers_are_asked_again_and_permanent_errors_stop(self):
        self.wizard().action_confirm()
        job = self.Job.search([('session_id', '=', self.session.id)])
        start = ('POST', '/v1/clips/%s/start' % job.job_key)
        self.worker.lose_next.add(start)
        self.step(job)
        self.assertEqual((job.state, job.failures), ('upload', 1))
        self.assertTrue(job.next_check)
        uploads = len([c for c in self.worker.calls if '/parts/' in c[1]])
        self.step(job)
        self.assertEqual((job.state, job.failures, job.next_check), ('waiting', 0, False))
        self.assertEqual(len([c for c in self.worker.calls if '/parts/' in c[1]]), uploads)
        del self.worker.jobs[job.job_key]
        self.step(job)
        self.assertEqual((job.state, set(job.clip_ids.mapped('state'))), ('failed', {'failed'}))

    def test_staff_cannot_create_or_read_clips(self):
        staff = self.env['res.users'].with_context(no_reset_password=True).create({
            'name': 'Clip staff', 'login': 'clip-staff',
            'groups_id': [Command.set([self.env.ref('edu_gvnn.group_edu_staff').id])]})
        with self.assertRaises(AccessError):
            self.session.with_user(staff).action_create_highlight_video()
        with self.assertRaises(AccessError):
            self.env['edu.session.clip'].with_user(staff).search([])

    def test_forms_show_the_button_and_the_clips(self):
        for record in (self.session, self.review):
            arch = record.get_view(view_type='form')['arch']
            self.assertIn('action_create_highlight_video', arch)
            self.assertIn('highlight_video_ids', arch)
            self.assertIn('edu_clip_autorefresh', arch)
        wizard = self.wizard()
        arch = wizard.get_view(view_type='form')['arch']
        self.assertIn('invisible="not preview_url"', arch)   # no YouTube link, no empty link to Odoo itself

    def test_menu_lists_the_clips_still_available(self):
        self.wizard().action_confirm()
        job = self.Job.search([('session_id', '=', self.session.id)])
        self.step(job)
        self.finish(job, 2)
        self.step(job)
        action = self.env.ref('edu_review_shadow.action_clip')
        self.assertEqual(self.env.ref('edu_review_shadow.menu_clip').action, action)
        self.assertEqual(action.res_model, 'edu.session.clip')
        Clip = self.env['edu.session.clip']
        self.assertEqual(Clip.search([('state', '=', 'done'), ('expires_at', '>', fields.Date.today())]),
                         job.clip_ids[0])
        job.expires_at = fields.Datetime.now() - timedelta(days=1)
        self.assertFalse(Clip.search([('state', '=', 'done'), ('expires_at', '>', fields.Date.today())]))
        self.assertIn('session_id', Clip.get_view(action.view_id.id, 'tree')['arch'])


@tagged('post_install', '-at_install')
class TestHighlightDownload(HttpCase, ClipBase):
    def test_download_is_for_managers_and_passes_the_file_through(self):
        self.wizard().action_confirm()
        job = self.Job.search([('session_id', '=', self.session.id)])
        self.step(job)
        self.finish(job)
        self.step(job)
        clip = job.clip_ids[0]
        url = clip.action_download()['url']
        self.session = None                                # HttpCase keeps the web session under this name
        for role in ('manager', 'staff'):
            self.env['res.users'].with_context(no_reset_password=True).create({
                'name': role, 'login': 'clip-' + role, 'password': 'clip-%s-password' % role,
                'groups_id': [Command.set([self.env.ref('edu_gvnn.group_edu_' + role).id,
                                           self.env.ref('base.group_user').id])]})
        calls = []

        class File(Response):
            def iter_content(self, size):
                yield from (b'mp4-', b'bytes')

        def worker(record, method, path, **kwargs):
            calls.append((method, path, kwargs))
            return File(status, headers={'Content-Length': '9'} if status == 200 else {})

        status = 200
        self.env.flush_all()
        with patch.object(type(self.env['edu.session.review.shadow']), '_worker', autospec=True, side_effect=worker):
            self.assertIn('/web/login', self.url_open(url, allow_redirects=False).headers.get('Location', ''))
            self.authenticate('clip-staff', 'clip-staff-password')
            self.assertEqual(self.url_open(url).status_code, 404)
            self.assertFalse(calls)
            self.authenticate('clip-manager', 'clip-manager-password')
            answer = self.url_open(url)
            self.assertEqual((answer.status_code, answer.content), (200, b'mp4-bytes'))
            self.assertIn('highlight-2052-03-01-phan1-2244-2445.mp4', answer.headers['Content-Disposition'])
            self.assertEqual(calls[0][:2], ('GET', '/v1/clips/%s/files/1' % job.job_key))
            status = 404
            self.assertEqual(self.url_open(url).status_code, 404)
            status = 500
            self.assertEqual(self.url_open(url).status_code, 502)
        with patch.object(type(self.env['edu.session.review.shadow']), '_worker', autospec=True,
                          side_effect=shadow_module.ShadowError('worker_transport:ReadTimeout')):
            self.assertEqual(self.url_open(url).status_code, 502)

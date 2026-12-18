import time
from datetime import timedelta

from odoo import Command, fields
from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.tests import tagged

from .test_shadow import VIDEO, ShadowBase

PART2 = 'https://drive.google.com/file/d/2AbCdEfGhIjKlMnOpQrStUvWxYz012345/view'


def segment(start_part, start, end_part, end, **values):
    return dict({'start_part': start_part, 'start_seconds': start, 'end_part': end_part, 'end_seconds': end},
                **values)


class SplitBase(ShadowBase):
    """A testing session with two Drive parts; helpers shared with the step 2 tests (test_test_video)."""

    def setUp(self):
        super().setUp()
        self.env.user.groups_id |= self.env.ref('edu_gvnn.group_edu_manager')
        self.env.ref('edu_review_shadow.cron_split_previews').active = True
        self.session.attendee_ids.unlink()          # a testing session has no roster (edu_gvnn rule)
        self.session.session_type = 'testing'
        self.env['edu.session.recording.part'].create({
            'session_id': self.session.id, 'number': 2, 'google_drive_url': PART2})
        self.Job = self.env['edu.session.split.job']
        self.billing = self.session.read(['student_hours', 'teacher_hours', 'attendee_ids'])[0]

    def step(self, job):
        job._advance(time.monotonic() + 600)

    def ready_preview(self, durations=(1654.5, 1845.4), state='done', proposal=None):
        self.session.test_split_request_preview()
        job = self.Job.search([('session_id', '=', self.session.id)], limit=1)
        self.step(job)
        result = {'expires': (fields.Datetime.now() + timedelta(days=14)).timestamp(),
                  'previews': [{'number': n, 'state': 'done', 'error': None, 'size': 9, 'duration': d}
                               for n, d in enumerate(durations, 1)]}
        if proposal is not None:
            result['proposal'] = proposal
        self.worker.jobs[job.job_key].update(state=state, result=result)
        self.step(job)
        return job

    def finish_proposal(self, job, proposal):
        self.worker.jobs[job.job_key]['state'] = 'done'
        self.worker.jobs[job.job_key]['result']['proposal'] = proposal
        self.step(job)



@tagged('post_install', '-at_install')
class TestSpeakingTestSplit(SplitBase):
    def test_preview_is_made_once_for_all_parts(self):
        data = self.session.test_split_data()
        self.assertEqual(data['preview']['status'], 'Chưa có bản xem trước.')
        self.assertEqual([p['preview_url'] for p in data['parts']], [False, False])
        self.session.test_split_request_preview()
        self.session.test_split_request_preview()                # double click
        job = self.Job.search([('session_id', '=', self.session.id)])
        self.assertEqual(len(job), 1)
        self.assertTrue(self.session.test_split_data()['preview']['pending'])
        self.step(job)
        sent = self.worker.jobs[job.job_key]
        self.assertEqual([p['number'] for p in sent['spec']['parts']], [1, 2])
        self.assertEqual(sent['spec']['propose'], True)          # the AI proposal comes with every new preview
        self.assertEqual(sent['data'], {1: VIDEO, 2: VIDEO})
        self.assertTrue(all(path.startswith('/v1/splits/') for _method, path in self.worker.calls))
        self.assertEqual(job.state, 'waiting')
        job = self.ready_preview()
        data = self.session.test_split_data()
        self.assertTrue(data['preview']['available'])
        self.assertEqual([(p['duration'], p['preview_url']) for p in data['parts']], [
            (1654.5, '/edu-test-split/preview/%s/1' % self.session.id),
            (1845.4, '/edu-test-split/preview/%s/2' % self.session.id)])
        self.assertEqual(len(self.Job.search([('session_id', '=', self.session.id)])), 1)
        job.expires_at = fields.Datetime.now() - timedelta(minutes=1)
        self.assertIn('hết hạn', self.session.test_split_data()['preview']['status'])
        self.session.test_split_request_preview()                # a new worker job after expiry
        self.assertEqual(self.Job.search_count([('session_id', '=', self.session.id)]), 2)

    def test_failed_preview_and_changed_link(self):
        self.session.test_split_request_preview()
        job = self.Job.search([('session_id', '=', self.session.id)])
        self.step(job)
        self.worker.jobs[job.job_key].update(state='failed', result={'previews': [
            {'number': 1, 'state': 'failed', 'error': 'preview_failed'}]})
        self.step(job)
        self.assertEqual(job.state, 'failed')
        self.assertTrue(self.session.test_split_data()['preview']['status'].startswith('Lỗi'))
        job = self.ready_preview()
        self.session.google_drive_url = 'https://drive.google.com/file/d/1ZyXwVuTsRqPoNmLkJiHgFeDcBa98765/view'
        data = self.session.test_split_data()
        self.assertFalse(data['preview']['available'])
        self.assertIn('Link Drive đã thay đổi', data['preview']['status'])
        self.assertIsNone(job._open_preview(1))

    def test_segments_are_saved_across_parts_without_touching_attendance(self):
        self.ready_preview()
        student = self.env['edu.student'].create({'name_vi': 'Daisy Test'})
        data = self.session.test_split_save([
            segment(1, 1621, 2, 408.2, student_id=student.id, heard_name='Daisy'),     # across the joint
            segment(1, 230, 1, 638, heard_name='Anna'),
        ])
        self.assertEqual([(s['heard_name'], s['start_part'], s['end_part']) for s in data['segments']],
                         [('Anna', 1, 1), ('Daisy', 1, 2)])
        self.assertEqual(data['segments'][1]['student_name'], student.name)
        self.assertEqual(self.session.test_segment_count, 2)
        self.assertEqual(self.session.read(['student_hours', 'teacher_hours', 'attendee_ids'])[0], self.billing)
        self.session.test_split_save([segment(1, 230, 1, 638)])                      # replaces the list
        self.assertEqual(len(self.session.test_segment_ids), 1)
        self.assertFalse(self.session.test_segment_ids.student_id)

    def test_segment_times_are_checked(self):
        self.ready_preview()
        for bad in ([segment(1, 100, 1, 103)],                     # shorter than 5 seconds
                    [segment(1, 100, 1, 100 + 31 * 60)],           # longer than 30 minutes
                    [segment(1, 600, 1, 500)],
                    [segment(1, 1600, 1, 1700)],                   # part 1 is 27:34 long
                    [segment(3, 0, 3, 60)],
                    [segment(1, 100, 1, 400), segment(1, 390, 1, 600)],
                    [segment(1, 1600, 2, 100), segment(2, 50, 2, 300)],
                    [{'start_part': 1}]):
            with self.subTest(bad=bad), self.assertRaises(ValidationError):
                self.session.test_split_save(bad)
        self.session.test_split_save([segment(1, 100, 1, 400), segment(1, 400, 1, 600)])   # touching is fine
        self.assertEqual(len(self.session.test_segment_ids), 2)

    def test_durations_come_from_the_ai_report_before_a_preview_exists(self):
        self.review.source_signature = self.session._review_signature()
        for number, duration in ((1, 1600), (2, 1800)):
            self.env['edu.session.review.part'].create({'review_id': self.review.id, 'number': number,
                                                        'duration': duration, 'source_url': 'x', 'file_id': 'x'})
        data = self.session.test_split_data()
        self.assertEqual([p['duration'] for p in data['parts']], [1600, 1800])
        self.assertFalse(data['preview']['available'])
        self.session.test_split_save([segment(1, 10, 1, 300)])

    def test_only_managers_and_testing_sessions(self):
        staff = self.env['res.users'].with_context(no_reset_password=True).create({
            'name': 'Split staff', 'login': 'split-staff',
            'groups_id': [Command.set([self.env.ref('edu_gvnn.group_edu_staff').id])]})
        for call in (lambda s: s.action_open_test_split(), lambda s: s.test_split_data(),
                     lambda s: s.test_split_save([])):
            with self.assertRaises(AccessError):
                call(self.session.with_user(staff))
        with self.assertRaises(AccessError):
            self.env['edu.session.test.segment'].with_user(staff).search([])
        action = self.session.action_open_test_split()
        self.assertEqual((action['tag'], action['params']['session_id']), ('edu_test_split_editor', self.session.id))
        self.session.session_type = 'lesson'
        with self.assertRaises(UserError):
            self.session.action_open_test_split()

    def test_ai_proposal_arrives_after_the_previews(self):
        anna = self.env['edu.student'].create({'name_vi': 'Anna'})
        job = self.ready_preview(state='running', proposal={'state': 'running'})
        self.assertEqual((job.state, job.proposal_state), ('done', 'waiting'))
        data = self.session.test_split_data()
        self.assertTrue(data['preview']['available'] and data['proposal']['pending'])    # watch while the AI works
        self.assertIn('AI đang nghe video', data['proposal']['status'])
        self.assertEqual(self.Job.search([('state', '=', 'done'), ('proposal_state', '=', 'waiting')]), job)
        self.finish_proposal(job, {'state': 'done', 'voices': True, 'segments': [
            segment(1, 230.6, 1, 638.7, heard_name=anna.name.title(), closed=True),
            segment(1, 1621.8, 2, 408.6, heard_name='Daisy', closed=True),
            segment(2, 420.4, 2, 868.9, heard_name='Nobody / Anna', closed=False)]})
        data = self.session.test_split_data()
        self.assertEqual(job.proposal_state, 'done')
        self.assertFalse(data['proposal']['pending'])
        self.assertIn('AI đề xuất 3 đoạn', data['proposal']['status'])
        rows = data['proposal']['segments']
        self.assertEqual([(r['student_id'], r['heard_name'], r['closed']) for r in rows], [
            (anna.id, 'Anna', True), (False, 'Daisy', True), (anna.id, 'Nobody / Anna', False)])
        self.assertFalse(self.session.test_segment_ids)          # nothing is saved before giáo vụ checks
        self.assertEqual(self.session.read(['student_hours', 'teacher_hours', 'attendee_ids'])[0], self.billing)
        self.session.test_split_save([{k: r[k] for k in ('student_id', 'heard_name', 'start_part', 'start_seconds',
                                                         'end_part', 'end_seconds')} for r in rows])
        self.assertEqual(self.session.test_segment_count, 3)

    def test_a_failed_proposal_keeps_the_previews(self):
        job = self.ready_preview(state='running', proposal={'state': 'running'})
        self.finish_proposal(job, {'state': 'failed', 'error': 'no_segments'})
        data = self.session.test_split_data()
        self.assertTrue(data['preview']['available'])
        self.assertEqual(data['proposal']['segments'], [])
        self.assertIn('không nghe thấy câu hỏi tên', data['proposal']['status'])
        self.assertTrue(data['proposal']['can_request'])
        self.worker.jobs[job.job_key]['state'] = 'done'
        self.session.test_split_request_proposal()               # ask again on the same previews
        self.assertEqual(job.proposal_state, 'waiting')
        self.assertIn(('POST', '/v1/splits/%s/propose' % job.job_key), self.worker.calls)
        self.assertEqual(self.Job.search_count([('session_id', '=', self.session.id)]), 1)

    def test_a_preview_made_before_the_ai_can_ask_for_it(self):
        job = self.ready_preview()
        job.write({'proposal_state': False})                    # as job 1 on .128, made on 16/12 before the AI
        self.assertTrue(self.session.test_split_data()['proposal']['can_request'])
        self.session.test_split_request_proposal()
        self.session.test_split_request_proposal()               # double click: one request
        self.assertEqual(self.worker.calls.count(('POST', '/v1/splits/%s/propose' % job.job_key)), 1)
        self.assertEqual(self.worker.jobs[job.job_key]['spec']['propose'], True)
        self.finish_proposal(job, {'state': 'done', 'voices': False, 'segments': [segment(1, 10, 1, 300, heard_name='Ken')]})
        self.assertEqual(job.proposal_state, 'done')
        self.assertTrue(self.session.test_split_data()['preview']['available'])

    def test_a_worker_without_the_ai_fails_only_the_proposal(self):
        job = self.ready_preview()                              # done, no 'proposal' in the result
        self.assertEqual((job.state, job.proposal_state, job.proposal_error), ('done', 'failed', 'proposal_missing'))
        self.assertTrue(self.session.test_split_data()['preview']['available'])

    def test_a_lost_worker_job_fails_only_the_proposal(self):
        job = self.ready_preview(state='running', proposal={'state': 'running'})
        del self.worker.jobs[job.job_key]
        self.step(job)
        self.assertEqual((job.state, job.proposal_state, job.proposal_error), ('done', 'failed', 'worker_job_missing'))

    def test_switched_off_cron_refuses_new_previews(self):
        self.env.ref('edu_review_shadow.cron_split_previews').active = False
        with self.assertRaises(UserError):
            self.session.test_split_request_preview()
        self.assertFalse(self.Job.search([('session_id', '=', self.session.id)]))

    def test_form_shows_the_button_for_testing_sessions(self):
        arch = self.session.get_view(view_type='form')['arch']
        self.assertIn('action_open_test_split', arch)
        self.assertIn("session_type != 'testing'", arch)

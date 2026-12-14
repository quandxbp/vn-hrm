from lxml import etree
from odoo import fields
from odoo.exceptions import AccessError, UserError
from odoo.tests import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestWeekLock(TransactionCase):
    def setUp(self):
        super().setUp()
        self.week = self.env['edu.week'].create({
            'number': 88001, 'date_from': '2044-02-01', 'date_to': '2044-02-07'})
        self.next_week = self.env['edu.week'].create({
            'number': 88002, 'date_from': '2044-02-08', 'date_to': '2044-02-14'})
        self.teacher = self.env['edu.teacher'].create({'name': 'Weekly Lock Teacher'})
        self.env['edu.teacher.rate'].create({
            'teacher_id': self.teacher.id, 'date_from': '2044-01-01', 'rate': 200000})
        self.student = self.env['edu.student'].create({'name_vi': 'Weekly Lock Student'})
        self.lesson = self.env['edu.session'].create({
            'date': '2044-02-01', 'teacher_id': self.teacher.id, 'time_start': 20, 'time_end': 20.5,
            'google_drive_url': 'https://drive.google.com/file/d/week_locked_first_12345/view',
            'attendee_ids': [fields.Command.create({'student_id': self.student.id})]})
        self.part = self.env['edu.session.recording.part'].create({
            'session_id': self.lesson.id, 'number': 2,
            'google_drive_url': 'https://drive.google.com/file/d/week_locked_second_12345/view'})

    def assertBlocked(self, call):
        with self.assertRaises(UserError), self.env.cr.savepoint():
            call()

    def test_lock_covers_session_create_write_unlink_sudo_and_context(self):
        self.week.action_lock()
        self.assertTrue(self.lesson.week_locked)
        for values in [{'note': 'changed'}, {'date': '2044-02-09'}, {'week_id': False},
                       {'time_start': 19}, {'paid': True}, {'state': 'cancel'}]:
            self.assertBlocked(lambda values=values: self.lesson.sudo().with_context(
                edu_payroll_internal=True).write(values))
        self.assertBlocked(self.lesson.unlink)
        self.assertBlocked(lambda: self.env['edu.session'].create({
            'teacher_id': self.teacher.id, 'date': '2044-02-02', 'week_id': self.next_week.id}))
        outside = self.env['edu.session'].create({'teacher_id': self.teacher.id, 'date': '2044-02-08'})
        self.assertBlocked(lambda: outside.write({'date': '2044-02-03'}))
        self.assertBlocked(lambda: outside.write({'week_id': self.week.id}))
        self.assertBlocked(lambda: self.week.write({'date_to': '2044-02-06'}))
        self.assertBlocked(self.week.unlink)
        self.week.action_unlock()
        self.lesson.write({'note': 'Allowed after reopening'})
        self.assertFalse(self.lesson.week_locked)

    def test_children_and_reparenting_are_guarded(self):
        outside = self.env['edu.session'].create({'teacher_id': self.teacher.id, 'date': '2044-02-08',
            'attendee_ids': [fields.Command.create({'student_id': self.student.id})]})
        self.week.action_lock()
        attendee = self.lesson.attendee_ids
        self.assertBlocked(lambda: attendee.write({'present': False}))
        self.assertBlocked(attendee.unlink)
        self.assertBlocked(lambda: outside.attendee_ids.write({'session_id': self.lesson.id}))
        self.assertBlocked(lambda: self.env['edu.session.attendee'].create({
            'session_id': self.lesson.id, 'student_id': self.student.id}))
        self.assertBlocked(lambda: self.part.write({'youtube_url': 'https://youtu.be/secondvideo'}))
        self.assertBlocked(self.part.unlink)
        self.assertBlocked(lambda: self.env['edu.session.recording.part'].create({
            'session_id': self.lesson.id, 'number': 3,
            'google_drive_url': 'https://drive.google.com/file/d/week_locked_third_12345/view'}))
        self.week.action_unlock()
        attendee.write({'present': False})
        self.part.write({'youtube_url': 'https://youtu.be/secondvideo'})

    def test_teacher_endpoints_reject_even_stale_pages_and_noops(self):
        page = self.env['edu.public.schedule'].with_user(self.env.ref('base.public_user'))
        token = self.teacher.schedule_edit_token
        version = page._recording_version(self.lesson)
        original = self.lesson.google_drive_url
        self.week.action_lock()
        self.assertEqual(page._save_recording(token, self.lesson.id, original, original)[0], 409)
        self.assertEqual(page._save_recordings(token, self.lesson.id, original,
            [str(self.part.id)], [self.part.google_drive_url], version)[0], 409)
        self.assertTrue(self.lesson.attendee_ids.present)
        self.week.action_unlock()
        self.assertEqual(page._save_recording(token, self.lesson.id, original, original)[0], 200)

    def test_only_manager_can_change_lock_and_payroll_lock_still_applies(self):
        staff = self.env['res.users'].with_context(no_reset_password=True).create({
            'name': 'Week Lock Staff', 'login': 'week-lock-staff',
            'groups_id': [fields.Command.set([self.env.ref('edu_gvnn.group_edu_staff').id])]})
        with self.assertRaises(AccessError), self.env.cr.savepoint():
            self.week.with_user(staff).action_lock()
        self.week.action_lock()
        self.assertTrue(self.week.locked_by)
        self.assertTrue(self.week.locked_at)
        self.assertBlocked(lambda: self.lesson.with_user(staff).write({'note': 'blocked'}))
        self.week.action_unlock()
        period = self.env['edu.payroll.period'].create({'date_from': '2044-02-01'})
        period.action_lock()
        self.week.action_lock()
        self.week.action_unlock()
        self.assertTrue(self.lesson.paid)
        self.assertBlocked(lambda: self.lesson.write({'note': 'Payroll still locked'}))

    def test_views_make_locked_lessons_readonly(self):
        for xmlid, kind in [('view_edu_session_tree', 'tree'), ('view_edu_session_video_tree', 'tree'),
                            ('view_edu_session_form', 'form')]:
            arch = etree.fromstring(self.env['edu.session'].get_view(
                view_id=self.env.ref('edu_gvnn.' + xmlid).id, view_type=kind)['arch'])
            self.assertTrue(arch.xpath('//field[@name="week_locked"]'))
            for node in arch.xpath('//field[@name="time_start"]'):
                self.assertIn('week_locked', node.get('readonly', ''))

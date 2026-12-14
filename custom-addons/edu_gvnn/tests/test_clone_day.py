from datetime import date

from odoo import fields
from odoo.exceptions import UserError
from odoo.tests import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestCloneDay(TransactionCase):
    def setUp(self):
        super().setUp()
        self.source = self.env['edu.week'].create({
            'number': 99001, 'date_from': '2035-01-01', 'date_to': '2035-01-07'})
        self.target = self.env['edu.week'].create({
            'number': 99002, 'date_from': '2035-03-05', 'date_to': '2035-03-11'})
        self.teacher = self.env['edu.teacher'].create({'name': 'Clone Day Teacher'})
        self.env['edu.teacher.rate'].create({'teacher_id':self.teacher.id,'date_from':'2035-01-01','rate':200000})
        self.student = self.env['edu.student'].create({'name_vi': 'Clone Day Student'})
        self.lesson = self.env['edu.session'].create({
            'date': '2035-01-01', 'teacher_id': self.teacher.id, 'time_start': 18, 'time_end': 18.5,
            'student_hours': 1, 'teacher_hours': .25, 'note': 'Old note',
            'google_drive_url': 'https://drive.google.com/file/d/clone_day_source_12345/view',
            'youtube_url': 'https://youtu.be/oldrecording',
            'attendee_ids': [fields.Command.create({'student_id': self.student.id, 'present': False, 'score': 8})]})
        self.lesson.write({'teacher_rate': 100000, 'paid': True})
        self.other_day = self.env['edu.session'].create({
            'date': '2035-01-02', 'teacher_id': self.teacher.id, 'time_start': 19, 'time_end': 19.5})

    def wizard(self, **values):
        return self.env['edu.clone.week.wizard'].create({
            'copy_scope': 'day', 'source_week_id': self.source.id, **values})

    def test_copy_one_session_opens_new_record_and_rejects_duplicate(self):
        second_student = self.env['edu.student'].create({'name_vi': 'Clone Second Student'})
        self.lesson.with_context(edu_payroll_internal=True).write({'paid': False})
        self.lesson.write({
            'attendee_ids': [fields.Command.create({'student_id': second_student.id})],
        })
        self.source.action_lock()
        Wizard = self.env['edu.clone.week.wizard'].with_context(
            active_model='edu.session', active_id=self.lesson.id, default_copy_scope='session',
        )
        wizard = Wizard.create({})
        self.assertEqual(wizard.source_session_id, self.lesson)
        self.assertEqual(wizard.destination_date, date(2035, 3, 5))
        action = wizard.action_clone()
        new = wizard.created_ids
        self.assertEqual(action['res_id'], new.id)
        self.assertEqual(wizard.action_clone()['res_id'], new.id)
        self.assertEqual(new.attendee_ids.student_id, self.student | second_student)
        self.assertEqual(new.state, 'planned')
        self.assertFalse(new.paid or new.youtube_url or new.google_drive_url or new.note)
        self.assertTrue(self.source.is_locked)
        with self.assertRaisesRegex(UserError, 'Đã có buổi cùng khung giờ'):
            Wizard.create({}).action_clone()
        self.assertEqual(self.target.session_count, 1)

    def test_copy_one_session_creates_only_the_next_week(self):
        wizard = self.wizard(copy_scope='session', source_week_id=self.target.id,
                             source_session_id=self.other_day.id)
        self.assertEqual(wizard.destination_date, date(2035, 3, 13))
        with self.assertRaises(UserError):
            wizard.action_clone()
        wizard.source_session_id = self.env['edu.session'].create({
            'date': '2035-03-06', 'teacher_id': self.teacher.id,
            'time_start': 20, 'time_end': 20.5,
        })
        wizard.action_clone()
        self.assertEqual(wizard.created_ids.date, date(2035, 3, 13))
        self.assertEqual(wizard.created_ids.week_id.number, self.target.number + 1)

    def test_monday_defaults_and_only_selected_day_is_copied(self):
        self.lesson.with_context(edu_payroll_internal=True).write({'pay_teacher_when_absent':True})
        wizard = self.wizard()
        self.assertEqual(wizard.source_date, date(2035, 1, 1))
        self.assertEqual(wizard.destination_week_id, self.target)
        self.assertEqual(wizard.destination_date, date(2035, 3, 5))
        self.assertEqual(wizard.source_count, 1)
        weeks_before = self.env['edu.week'].search_count([])
        wizard.action_clone()
        new = wizard.created_ids
        self.assertEqual(len(new), 1)
        self.assertEqual(new.week_id, self.target)
        self.assertEqual(new.date, date(2035, 3, 5))
        self.assertEqual((new.time_start, new.time_end), (18, 18.5))
        self.assertEqual((new.student_hours, new.teacher_hours), (1, .25))
        self.assertEqual(new.state, 'planned')
        self.assertEqual(new.teacher_amount, 0)
        new.action_confirm_taught()
        self.assertEqual(new.teacher_amount, 50000)
        self.assertEqual(new.attendee_ids.student_id, self.student)
        self.assertTrue(new.attendee_ids.present)
        self.assertEqual(new.attendee_ids.score, 0)
        self.assertFalse(new.paid or new.note or new.google_drive_url or new.youtube_url)
        self.assertFalse(new.pay_teacher_when_absent)
        self.assertTrue(self.lesson.paid)
        self.assertFalse(self.lesson.attendee_ids.present)
        self.assertEqual(self.env['edu.week'].search_count([]), weeks_before)

    def test_repeated_requests_skip_existing_without_overwriting(self):
        first = self.wizard()
        first.action_clone()
        existing = first.created_ids
        existing.note = 'Keep target note'
        first.action_clone()
        second = self.wizard()
        second.action_clone()
        self.assertFalse(second.created_ids)
        self.assertTrue(second.completed)
        self.assertEqual(existing.note, 'Keep target note')
        self.assertEqual(self.env['edu.session'].search_count([('week_id', '=', self.target.id)]), 1)

    def test_locked_destination_is_rejected_without_creating(self):
        period = self.env['edu.payroll.period'].create({'date_from': '2035-03-01'})
        period.action_lock()
        wizard = self.wizard()
        with self.assertRaises(UserError):
            wizard.action_clone()
        self.assertFalse(wizard.completed)
        self.assertFalse(self.env['edu.session'].search_count([('week_id', '=', self.target.id)]))

    def test_dates_must_belong_to_selected_weeks_and_be_different(self):
        for values in [
            {'source_date': '2035-02-01'},
            {'destination_date': '2035-04-01'},
            {'destination_week_id': self.source.id},
            {'destination_week_id': False},
        ]:
            wizard = self.wizard(**values)
            with self.assertRaises(UserError):
                wizard.action_clone()
            self.assertFalse(wizard.completed)

    def test_cancelled_sources_optional_and_empty_day_rejected(self):
        self.lesson.with_context(edu_payroll_internal=True).write({'state': 'cancel'})
        wizard = self.wizard(include_cancelled=False)
        self.assertEqual(wizard.source_count, 0)
        with self.assertRaises(UserError):
            wizard.action_clone()
        wizard = self.wizard()
        wizard.action_clone()
        self.assertEqual(wizard.created_ids.state, 'planned')
        with self.assertRaises(UserError):
            self.wizard(source_date='2035-01-03').action_clone()

    def test_explicit_other_day_and_manager_permission(self):
        wizard = self.wizard(destination_date='2035-03-07')
        with self.assertRaises(UserError):
            wizard.with_user(self.env.ref('base.public_user')).action_clone()
        wizard.action_clone()
        self.assertEqual(wizard.created_ids.date, date(2035, 3, 7))

    def test_selected_session_defaults_source_date(self):
        values = self.env['edu.clone.week.wizard'].with_context(
            active_model='edu.session', active_ids=self.other_day.ids, default_copy_scope='day'
        ).default_get(['copy_scope', 'source_week_id', 'source_date'])
        self.assertEqual(values['source_week_id'], self.source.id)
        self.assertEqual(fields.Date.to_date(values['source_date']), self.other_day.date)

from odoo import fields
from odoo.exceptions import UserError
from odoo.tests import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestTuitionConfirmation(TransactionCase):
    def setUp(self):
        super().setUp()
        self.teacher = self.env['edu.teacher'].create({'name': 'Tuition Confirmation Teacher'})
        self.env['edu.teacher.rate'].create({'teacher_id': self.teacher.id, 'date_from': '2040-01-01',
                                           'rate': 115000, 'rate_pair': 135000})
        self.students = self.env['edu.student'].create([
            {'name_vi': 'Tuition Confirmation One', 'opening_balance': 500000},
            {'name_vi': 'Tuition Confirmation Two', 'opening_balance': 500000}])

    def lesson(self, **vals):
        return self.env['edu.session'].create({'date': '2059-02-03', 'teacher_id': self.teacher.id,
            'student_hours': .5, 'teacher_hours': .5,
            'attendee_ids': [fields.Command.create({'student_id': s.id}) for s in self.students], **vals})

    def test_new_schedule_only_reserves_forecast(self):
        lesson = self.lesson()
        self.assertEqual(lesson.state, 'planned')
        self.assertEqual(sum(lesson.attendee_ids.mapped('charge_amount')), 0)
        self.assertEqual(lesson.teacher_amount, 0)
        for student in self.students:
            self.assertEqual((student.balance, student.planned_amount, student.forecast_balance),
                             (500000, 100000, 400000))

    def test_bulk_confirmation_is_idempotent_and_keeps_cancelled(self):
        lessons = self.lesson() | self.lesson(date='2059-02-04')
        cancelled = self.lesson(date='2059-02-05', state='cancel')
        (lessons | cancelled).action_confirm_taught()
        (lessons | cancelled).action_confirm_taught()
        self.assertEqual(cancelled.state, 'cancel')
        self.assertEqual(set(lessons.mapped('state')), {'done'})
        for student in self.students:
            self.assertEqual((student.balance, student.learned_amount, student.planned_amount), (300000, 200000, 0))

    def test_absence_correction_refunds_only_that_student_and_reprices_teacher(self):
        lesson = self.lesson()
        lesson.action_confirm_taught()
        self.assertEqual(lesson.teacher_amount, 67500)
        attendee = lesson.attendee_ids.filtered(lambda a: a.student_id == self.students[0])
        attendee.present = False
        self.assertEqual(self.students[0].balance, 500000)
        self.assertEqual(self.students[1].balance, 400000)
        self.assertEqual(lesson.teacher_amount, 57500)
        attendee.present = True
        self.assertEqual(self.students[0].balance, 400000)

    def test_hour_correction_undo_and_restore(self):
        lesson = self.lesson()
        lesson.action_confirm_taught()
        lesson.write({'student_hours': .4, 'billing_adjustment_reason': 'Actual teaching time corrected'})
        self.assertEqual(self.students[0].balance, 420000)
        lesson.action_set_planned()
        self.assertEqual((self.students[0].balance, self.students[0].planned_amount), (500000, 80000))
        first, second = lesson.attendee_ids
        second.present = False
        roster_ids = lesson.attendee_ids.ids
        lesson.action_cancel()
        self.assertEqual(lesson.attendee_ids.ids, roster_ids)
        self.assertFalse(any(lesson.attendee_ids.mapped('present')))
        self.assertEqual((self.students[0].balance, self.students[0].planned_amount), (500000, 0))
        lesson.action_restore()
        self.assertEqual(lesson.state, 'planned')
        self.assertTrue(first.present)
        self.assertFalse(second.present)
        self.assertEqual((self.students[0].balance, self.students[0].planned_amount), (500000, 80000))

    def test_week_lock_blocks_whole_batch_and_later_attendance(self):
        open_lesson = self.lesson()
        week = self.env['edu.week'].create({'number': 9001, 'date_from': '2059-02-10', 'date_to': '2059-02-16'})
        locked_lesson = self.lesson(date='2059-02-10')
        week.action_lock()
        with self.assertRaises(UserError), self.env.cr.savepoint():
            (open_lesson | locked_lesson).action_confirm_taught()
        self.assertEqual(open_lesson.state, 'planned')
        with self.assertRaises(UserError), self.env.cr.savepoint():
            locked_lesson.attendee_ids[0].present = False

    def test_empty_selection_requires_explicit_choice(self):
        with self.assertRaises(UserError):
            self.env['edu.session'].action_confirm_taught()

    def test_copy_does_not_copy_taught_confirmation(self):
        lesson = self.lesson(state='done')
        self.assertEqual(lesson.copy({'date': '2059-02-06'}).state, 'planned')
        wizard = self.env['edu.clone.week.wizard'].new({})
        copied = self.env['edu.session'].create(wizard._clone_values(lesson, fields.Date.to_date('2059-02-04')))
        self.assertEqual(copied.state, 'planned')
        self.assertEqual(sum(copied.attendee_ids.mapped('charge_amount')), 0)

    def test_opening_cutoff_counts_only_following_confirmed_lessons(self):
        self.students.write({'opening_date': '2059-02-01'})
        self.lesson(date='2059-01-31', state='done')
        current = self.lesson()
        self.assertEqual(self.students[0].balance, 500000)
        current.action_confirm_taught()
        self.assertEqual(self.students[0].balance, 400000)

    def test_planned_does_not_pay_absence_exception(self):
        lesson = self.lesson(pay_teacher_when_absent=True)
        lesson.attendee_ids.write({'present': False})
        self.assertEqual(lesson.teacher_amount, 0)
        lesson.action_confirm_taught()
        self.assertEqual(lesson.teacher_amount, 67500)
        self.assertEqual(self.students[0].learned_amount, 0)

    def test_alert_uses_actual_balance_not_forecast(self):
        self.students.write({'opening_balance': 350000})
        lesson = self.lesson()
        self.assertFalse(self.students[0].fee_warning)
        lesson.action_confirm_taught()
        self.assertEqual(self.students[0].fee_warning, 'low')

    def test_week_overview_excludes_planned_from_taught(self):
        week = self.env['edu.week'].create({'number': 9002, 'date_from': '2059-03-03', 'date_to': '2059-03-09'})
        self.lesson(date='2059-03-03')
        self.lesson(date='2059-03-04', state='done')
        self.assertEqual((week.session_count, week.taught_count), (2, 1))

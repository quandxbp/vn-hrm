from odoo import fields
from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.tests import Form, TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestBillingBaseline(TransactionCase):
    def setUp(self):
        super().setUp()
        self.teacher = self.env['edu.teacher'].create({'name': 'Baseline Teacher'})
        self.env['edu.teacher.rate'].create({
            'teacher_id': self.teacher.id, 'date_from': '2041-01-01',
            'rate': 115000, 'rate_pair': 135000, 'rate_testing': 135000})
        self.students = self.env['edu.student'].create([
            {'name_vi': 'Baseline One'}, {'name_vi': 'Baseline Two'}])
        self.staff = self.env['res.users'].with_context(no_reset_password=True).create({
            'name': 'Baseline Staff', 'login': 'baseline-staff',
            'groups_id': [fields.Command.set(self.env.ref('edu_gvnn.group_edu_staff').ids)]})

    def lesson(self, **values):
        return self.env['edu.session'].create({
            'date': '2041-02-04', 'teacher_id': self.teacher.id, 'state': 'done',
            'time_start': 20, 'time_end': 20.5,
            'attendee_ids': [fields.Command.create({'student_id': student.id}) for student in self.students],
            **values})

    def test_create_defaults_explicit_zero_and_context(self):
        session = self.lesson(student_hours=0, teacher_hours=.25)
        self.assertEqual((session.student_hours_base, session.teacher_hours_base), (0, .25))
        self.assertFalse(session.billing_adjusted)
        planned = self.lesson(student_hours_base=1, teacher_hours_base=.5)
        self.assertEqual((planned.student_hours, planned.teacher_hours), (1, .5))
        contextual = self.env['edu.session'].with_context(default_student_hours=.75).create({
            'date': '2041-02-05', 'teacher_id': self.teacher.id})
        self.assertEqual((contextual.student_hours, contextual.student_hours_base), (.75, .75))

    def test_staff_adjustment_money_and_immutable_baseline(self):
        session = self.lesson()
        self.assertEqual((session.student_amount, session.teacher_amount), (100000, 67500))
        session.with_user(self.staff).write({
            'student_hours': .4, 'teacher_hours': .4,
            'billing_adjustment_reason': 'Video checked: only 21 minutes taught'})
        self.assertEqual((session.student_hours_base, session.teacher_hours_base), (.5, .5))
        self.assertEqual((session.student_amount, session.teacher_amount), (80000, 54000))
        self.assertTrue(session.billing_adjusted)
        self.assertNotIn('teacher_amount', session.with_user(self.staff).fields_get())
        with self.assertRaises(AccessError), self.env.cr.savepoint():
            session.with_user(self.staff).write({'teacher_hours_base': .4,
                                               'billing_adjustment_reason': 'Not allowed'})

    def test_teacher_hours_can_change_without_a_reason(self):
        session = self.lesson()
        staff_session = session.with_user(self.staff)
        staff_session.write({'teacher_hours': .4})
        self.assertFalse(session.billing_adjustment_reason)
        staff_session.write({'teacher_hours': .3, 'billing_adjustment_reason': 'Short lesson'})
        staff_session.write({'teacher_hours': .5})
        self.assertEqual(session.billing_adjustment_reason, 'Short lesson')
        self.assertFalse(session.billing_adjusted)

    def test_teacher_hours_preview_uses_attendance_and_manager_access(self):
        session = self.lesson(state='planned')
        self.assertEqual(session.teacher_amount, 0)
        self.assertEqual(session.teacher_hours_preview_rate * .4, 54000)
        session.with_user(self.staff).action_confirm_taught()
        session.attendee_ids[0].present = False
        self.assertEqual(session.teacher_hours_preview_rate * .4, 46000)
        draft = self.env['edu.session'].new({
            'teacher_id': self.teacher.id, 'date': session.date, 'state': 'done',
            'session_type': 'lesson', 'teacher_rate': 115000,
            'attendee_ids': [fields.Command.create({'student_id': student.id}) for student in self.students],
        })
        self.assertEqual(draft.teacher_hours_preview_rate, 135000)
        session.attendee_ids.present = False
        self.assertEqual(session.teacher_hours_preview_rate, 0)
        session.write({'state': 'cancel', 'pay_teacher_when_absent': True})
        self.assertEqual(session.teacher_hours_preview_rate, 135000)
        self.assertNotIn('teacher_hours_preview_rate', session.with_user(self.staff).fields_get())
        with self.assertRaises(AccessError):
            session.with_user(self.staff).read(['teacher_hours_preview_rate'])

    def test_student_hours_can_change_with_or_without_a_separate_reason(self):
        session = self.lesson(state='planned')
        self.assertEqual(session.student_amount, 0)
        self.assertEqual(session.student_hours_preview_rate * .4, 80000)
        self.assertNotIn('student_hours_preview_rate', session.with_user(self.staff).fields_get())
        session.write({'teacher_hours': .3, 'billing_adjustment_reason': 'Teacher adjustment'})
        staff_session = session.with_user(self.staff)
        staff_session.write({'student_hours': .35})
        self.assertFalse(session.student_hours_adjustment_reason)
        staff_session.write({
            'student_hours': .4,
            'student_hours_adjustment_reason': 'Student adjustment',
        })
        self.assertEqual(session.student_hours_adjustment_reason, 'Student adjustment')
        self.assertEqual(session.billing_adjustment_reason, 'Teacher adjustment')
        staff_session.write({'student_hours_adjustment_reason': False})
        self.assertFalse(session.student_hours_adjustment_reason)
        staff_session.action_confirm_taught()
        self.assertEqual(session.student_amount, 80000)
        session.write({'state': 'cancel'})
        self.assertEqual(session.student_hours_preview_rate, 0)

    def test_manager_can_correct_baseline_with_history(self):
        session = self.lesson()
        self.env.cr.precommit.run()
        session.write({'teacher_hours_base': .75, 'billing_adjustment_reason': 'Correct original plan'})
        self.assertEqual(session.teacher_hours, .5)
        self.assertEqual(session.teacher_amount, 67500)
        self.env.flush_all()
        self.env.cr.precommit.run()
        self.assertTrue(session.message_ids.tracking_value_ids.filtered(
            lambda value: value.field_id.name == 'teacher_hours_base'))
        with self.assertRaises(AccessError), self.env.cr.savepoint():
            session.write({'billing_baseline_origin': 'legacy'})

    def test_create_adjusted_and_invalid_baselines(self):
        session = self.lesson(student_hours_base=.5, student_hours=.4)
        self.assertTrue(session.billing_adjusted)
        self.assertFalse(session.student_hours_adjustment_reason)
        session = self.lesson(student_hours_base=.5, student_hours=.4,
                              billing_adjustment_reason='Historical correction')
        self.assertTrue(session.billing_adjusted)
        for field in ['student_hours_base', 'teacher_hours_base']:
            with self.assertRaises(ValidationError), self.env.cr.savepoint():
                self.lesson(**{field: -.5})

    def test_duplicate_and_clone_values_use_plan_not_adjusted_hours(self):
        session = self.lesson()
        session.write({'student_hours': .4, 'teacher_hours': .3,
                       'billing_adjustment_reason': 'Short lesson'})
        duplicate = session.copy({'date': '2041-02-06'})
        self.assertEqual((duplicate.student_hours, duplicate.teacher_hours), (.5, .5))
        self.assertFalse(duplicate.billing_adjusted or duplicate.billing_adjustment_reason)
        values = self.env['edu.clone.week.wizard']._clone_values(session, '2041-02-07')
        cloned = self.env['edu.session'].create(values)
        self.assertEqual((cloned.student_hours, cloned.teacher_hours), (.5, .5))
        self.assertEqual(cloned.billing_baseline_origin, 'planned')

    def test_week_and_payroll_locks_still_block_adjustment(self):
        session = self.lesson()
        week = self.env['edu.week'].create({'number': 99181, 'date_from': '2041-02-04', 'date_to': '2041-02-10'})
        session.week_id = week
        week.action_lock()
        with self.assertRaises(UserError), self.env.cr.savepoint():
            session.write({'teacher_hours': .4, 'billing_adjustment_reason': 'Locked'})
        week.action_unlock()
        session.with_context(edu_payroll_internal=True).write({'paid': True})
        with self.assertRaises(UserError), self.env.cr.savepoint():
            session.write({'student_hours_base': .8, 'billing_adjustment_reason': 'Locked payroll'})

    def test_initial_form_hours_are_captured_without_adjustment(self):
        with Form(self.env['edu.session'].with_context(default_date='2041-02-05'),
                  view=self.env.ref('edu_gvnn.view_edu_session_form')) as form:
            form.teacher_id = self.teacher
            form.date = fields.Date.to_date('2041-02-05')
            form.student_hours = .75
            form.teacher_hours = .25
        self.assertEqual((form.record.student_hours_base, form.record.teacher_hours_base), (.75, .25))
        self.assertFalse(form.record.billing_adjusted)

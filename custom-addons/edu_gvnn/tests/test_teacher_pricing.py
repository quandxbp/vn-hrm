import importlib.util
from pathlib import Path

from odoo import fields
from odoo.exceptions import UserError, ValidationError
from odoo.tests import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestTeacherPricing(TransactionCase):
    def setUp(self):
        super().setUp()
        self.teacher=self.env['edu.teacher'].create({'name':'Tariff Test Teacher'})
        self.rate=self.env['edu.teacher.rate'].create({'teacher_id':self.teacher.id,
            'date_from':'2026-01-01','rate':115000,'rate_pair':135000})
        self.students=self.env['edu.student'].create([{'name_vi':'Tariff Student One'},{'name_vi':'Tariff Student Two'}])

    def lesson(self, **values):
        return self.env['edu.session'].create({'teacher_id':self.teacher.id,'date':'2057-10-02',
            'teacher_hours':.5,'student_hours':1,'state':'done',
            'attendee_ids':[fields.Command.create({'student_id':s.id}) for s in self.students],**values})

    def test_actual_attendance_changes_unit_rate_without_changing_office_hours(self):
        session=self.lesson()
        self.assertEqual((session.teacher_rate_type,session.teacher_rate,session.teacher_amount),('pair',135000,67500))
        self.assertEqual(sum(session.attendee_ids.mapped('charge_amount')),400000)
        session.attendee_ids[1].present=False
        self.assertEqual((session.teacher_rate_type,session.teacher_rate,session.teacher_amount),('single',115000,57500))
        self.assertEqual(session.teacher_hours,.5)
        session.write({'teacher_hours': 1, 'billing_adjustment_reason': 'Office correction'})
        self.assertEqual(session.teacher_amount,115000)
        session.attendee_ids[1].present=True
        self.assertEqual(session.teacher_amount,135000)
        session.attendee_ids.write({'present':False})
        self.assertEqual((session.paid_hours,session.teacher_amount),(0,0))

    def test_removed_and_added_attendees_refresh_price(self):
        session=self.lesson()
        session.attendee_ids[1].unlink()
        self.assertEqual(session.teacher_amount,57500)
        self.env['edu.session.attendee'].create({'session_id':session.id,'student_id':self.students[1].id})
        self.assertEqual(session.teacher_amount,67500)
        session.action_cancel()
        self.assertEqual(session.teacher_amount,0)

    def test_absent_pay_is_opt_in_and_uses_scheduled_roster(self):
        session=self.lesson()
        session.attendee_ids.write({'present':False})
        self.assertEqual(session.teacher_amount,0)
        session.pay_teacher_when_absent=True
        self.assertEqual((session.teacher_rate_type,session.teacher_rate,session.teacher_amount),('pair',135000,67500))
        self.assertEqual(sum(session.attendee_ids.mapped('charge_amount')),0)
        session.attendee_ids[1].unlink()
        self.assertEqual((session.teacher_rate_type,session.teacher_rate,session.teacher_amount),('single',115000,57500))
        session.pay_teacher_when_absent=False
        self.assertEqual(session.teacher_amount,0)

    def test_absent_pay_keeps_actual_attendance_rule_when_someone_attends(self):
        session=self.lesson(pay_teacher_when_absent=True)
        session.attendee_ids[1].present=False
        self.assertEqual(session.teacher_amount,57500)
        session.attendee_ids[0].present=False
        self.assertEqual(session.teacher_amount,67500)
        session.attendee_ids[0].present=True
        self.assertEqual(session.teacher_amount,57500)

    def test_cancelled_lesson_can_explicitly_pay_without_student_charges(self):
        session=self.lesson()
        session.write({'state':'cancel','pay_teacher_when_absent':True})
        self.assertFalse(any(session.attendee_ids.mapped('present')))
        self.assertEqual(session.attendee_ids.student_id,self.students)
        self.assertEqual(session.teacher_amount,67500)
        self.assertEqual(sum(session.attendee_ids.mapped('charge_amount')),0)
        period=self.env['edu.payroll.period'].create({'date_from':'2057-10-01'})
        self.assertEqual(period.line_ids.amount,67500)
        period.action_lock()
        with self.assertRaises(UserError):
            session.pay_teacher_when_absent=False
        self.assertEqual(session.teacher_amount,67500)

    def test_absent_pay_requires_roster_to_choose_a_price(self):
        session=self.lesson(attendee_ids=[])
        with self.assertRaises(ValidationError),self.env.cr.savepoint():
            session.pay_teacher_when_absent=True

    def test_testing_remains_independent_of_absent_pay_flag(self):
        classroom=self.env['edu.class'].create({'name':'Absent-pay testing class'})
        session=self.lesson(session_type='testing',attendee_ids=[],class_ids=[fields.Command.set(classroom.ids)])
        before=session.teacher_amount
        session.pay_teacher_when_absent=True
        self.assertEqual(session.teacher_amount,before)
        session.action_cancel()
        self.assertEqual(session.teacher_amount,0)

    def test_effective_dates_and_price_edits_recompute_open_lessons(self):
        session=self.lesson(date='2026-01-01')
        self.assertEqual(session.teacher_rate,135000)
        self.rate.rate_pair=145000
        self.assertEqual(session.teacher_amount,72500)
        self.env['edu.teacher.rate'].create({'teacher_id':self.teacher.id,'date_from':'2026-02-01',
            'rate':200000,'rate_pair':220000})
        session.date='2026-02-01'
        self.assertEqual(session.teacher_amount,110000)
        session.date='2026-01-31'
        self.assertEqual(session.teacher_amount,72500)

    def test_testing_has_independent_rate_initially_equal_to_pair(self):
        classroom=self.env['edu.class'].create({'name':'Tariff testing class'})
        session=self.lesson(session_type='testing',attendee_ids=[],class_ids=[fields.Command.set(classroom.ids)])
        self.assertEqual(session.teacher_rate_type,'testing')
        self.assertEqual((session.teacher_rate,session.teacher_amount),(135000,67500))
        self.rate.rate_testing=150000
        self.assertEqual(session.teacher_amount,75000)
        self.assertEqual((self.rate.rate,self.rate.rate_pair),(115000,135000))
        self.rate.rate_pair=160000
        self.assertEqual((self.rate.rate_testing,session.teacher_amount),(150000,75000))
        session.write({'teacher_hours': 1, 'billing_adjustment_reason': 'Office correction'})
        self.assertEqual(session.teacher_amount,150000)

    def test_missing_rate_warns_and_prevents_payroll_lock(self):
        teacher=self.env['edu.teacher'].create({'name':'Teacher Without Tariff'})
        session=self.lesson(teacher_id=teacher.id)
        self.assertEqual(session.teacher_rate,0)
        self.assertEqual(session.warning,'no_rate')
        period=self.env['edu.payroll.period'].create({'date_from':'2057-10-01'})
        with self.assertRaises(UserError):
            period.action_lock()
        self.assertFalse(session.paid)
        self.assertEqual(period.state,'open')

    def test_locked_snapshot_and_rate_guards_are_preserved(self):
        session=self.lesson()
        period=self.env['edu.payroll.period'].create({'date_from':'2057-10-01'})
        period.action_lock()
        before=(session.teacher_rate,session.teacher_amount,period.total_amount)
        self.env['edu.teacher.rate'].create({'teacher_id':self.teacher.id,'date_from':'2057-09-01',
            'rate':300000,'rate_pair':400000})
        session._update_teacher_rate()
        self.assertEqual((session.teacher_rate,session.teacher_amount,period.total_amount),before)
        with self.assertRaises(UserError):
            self.rate.rate_pair=999999
        with self.assertRaises(UserError):
            self.rate.rate_testing=999999
        period.action_unlock()
        self.assertFalse(session.paid)
        self.assertEqual(session.teacher_amount,200000)
        self.assertEqual(period.total_amount,200000)

    def test_invalid_rates_are_rejected(self):
        for value in [-1,float('nan'),float('inf')]:
            with self.assertRaises(ValidationError),self.env.cr.savepoint():
                self.rate.write({'rate_pair':value})
            with self.assertRaises(ValidationError),self.env.cr.savepoint():
                self.rate.write({'rate_testing':value})

    def test_migration_seeds_confirmed_teachers_and_keeps_locked_money(self):
        session=self.lesson()
        period=self.env['edu.payroll.period'].create({'date_from':'2057-10-01'})
        period.action_lock()
        self.env.flush_all()
        self.env.cr.execute('UPDATE edu_session SET teacher_rate=200000,teacher_amount=100000 WHERE id=%s',[session.id])
        self.env.cr.execute('UPDATE edu_payroll_line SET amount=100000 WHERE period_id=%s',[period.id])
        self.env.invalidate_all()
        teacher=self.env['edu.teacher'].search([('name','=','SMITH')],limit=1) or self.env['edu.teacher'].create({'name':'SMITH'})
        path=Path(__file__).resolve().parents[1]/'migrations/17.0.1.18.8/post-migration.py'
        spec=importlib.util.spec_from_file_location('teacher_pricing_migration',path)
        migration=importlib.util.module_from_spec(spec)
        spec.loader.exec_module(migration)
        migration.migrate(self.env.cr,'17.0.1.18.7')
        migration.migrate(self.env.cr,'17.0.1.18.7')
        self.env.invalidate_all()
        self.assertEqual((teacher._get_rate('2026-01-01'),teacher._get_rate('2026-01-01',2)),(115000,135000))
        self.assertEqual((session.teacher_rate,session.teacher_amount,period.total_amount),(200000,100000,100000))

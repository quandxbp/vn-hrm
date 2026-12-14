import importlib.util
from pathlib import Path

from odoo.exceptions import UserError, ValidationError
from odoo.tests import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestMonetaryFactors(TransactionCase):
    def setUp(self):
        super().setUp()
        self.env['ir.config_parameter'].sudo().set_param('edu_gvnn.block_price', 100000)
        self.teacher = self.env['edu.teacher'].create({'name': 'Factor Teacher'})
        self.env['edu.teacher.rate'].create({'teacher_id':self.teacher.id,'date_from':'2048-01-01','rate':200000})
        self.student = self.env['edu.student'].create({'name_vi': 'Factor Student'})

    def session(self, **values):
        return self.env['edu.session'].create({
            'date': '2049-10-02', 'teacher_id': self.teacher.id, 'state': 'done',
            'time_start': 18, 'time_end': 19,
            'attendee_ids': [(0, 0, {'student_id': self.student.id})], **values})

    def test_independent_factors_and_money(self):
        session = self.session(student_hours=1, teacher_hours=0.5)
        self.assertEqual(session.minutes, 60)
        self.assertEqual(session.attendee_ids.charge_amount, 200000)
        self.assertEqual(session.teacher_amount, 100000)
        session.write({'time_start': 17, 'time_end': 19, 'minutes': 120})
        self.assertEqual((session.student_hours, session.teacher_hours), (1, 0.5))
        self.assertEqual(session.teacher_amount, 100000)
        self.assertEqual(session.attendee_ids.charge_amount, 200000)

    def test_default_half_factor_is_not_derived_from_duration(self):
        session = self.session(time_end=20)
        self.assertEqual((session.student_hours, session.teacher_hours), (0.5, 0.5))
        self.assertEqual(session.teacher_rate, 200000)
        self.assertEqual(session.teacher_amount, 100000)
        self.assertEqual(session.attendee_ids.charge_amount, 100000)

    def test_legacy_block_minutes_does_not_change_money(self):
        self.env['ir.config_parameter'].sudo().set_param('edu_gvnn.block_minutes', 45)
        session = self.session(student_hours=1)
        self.assertEqual(session.attendee_ids.charge_amount, 200000)

    def test_zero_absence_and_cancellation(self):
        session = self.session(student_hours=0, teacher_hours=0)
        self.assertEqual(session.teacher_amount, 0)
        self.assertEqual(session.attendee_ids.charge_amount, 0)
        session.write({'student_hours': 1, 'teacher_hours': 0.5, 'billing_adjustment_reason': 'Office correction'})
        session.attendee_ids.present = False
        self.assertEqual(session.teacher_amount, 0)
        self.assertEqual(session.attendee_ids.charge_amount, 0)
        session.attendee_ids.present = True
        session.state = 'cancel'
        self.assertEqual(session.teacher_amount, 0)
        self.assertEqual(session.attendee_ids.charge_amount, 0)

    def test_negative_factors_rejected(self):
        for field in ('student_hours', 'teacher_hours'):
            with self.assertRaises(ValidationError), self.env.cr.savepoint():
                self.session(**{field: -0.5})

    def test_two_students_and_open_month_payroll(self):
        session = self.session(student_hours=1, teacher_hours=0.5)
        other = self.env['edu.student'].create({'name_vi': 'Factor Second Student'})
        session.attendee_ids.create({'session_id': session.id, 'student_id': other.id})
        self.assertEqual(sum(session.attendee_ids.mapped('charge_amount')), 400000)
        self.assertEqual(session.teacher_amount, 100000)
        period = self.env['edu.payroll.period'].create({'date_from': '2049-10-01'})
        line = period.line_ids.filtered(lambda line: line.teacher_id == self.teacher)
        self.assertEqual((line.hours, line.amount), (0.5, 100000))
        self.assertEqual(period.state, 'open')
        self.assertFalse(session.paid)
        period.action_lock()
        with self.assertRaises(UserError):
            session.write({'teacher_hours': 1})
        self.assertEqual(session.teacher_amount, 100000)

    def test_teacher_history_is_independent_of_student_fixed_conversion(self):
        self.env['edu.teacher.rate'].create({
            'teacher_id': self.teacher.id, 'date_from': '2049-01-01', 'rate': 300000})
        session = self.session()
        self.assertEqual(session.teacher_amount, 150000)
        self.assertEqual(session.student_amount, 100000)

    def test_legacy_price_settings_cannot_override_office_input(self):
        self.env['ir.config_parameter'].sudo().set_param('edu_gvnn.block_price', 777)
        session = self.session(student_hours=0.75, teacher_hours=1.5, teacher_rate=777)
        session.attendee_ids.block_price = 777
        self.assertEqual(session.attendee_ids.charge_amount, 150000)
        self.assertEqual(session.teacher_amount, 300000)
        period = self.env['edu.payroll.period'].create({'date_from': '2049-10-01'})
        period.action_lock()
        self.assertEqual(session.teacher_rate, 200000)
        self.assertEqual(session.attendee_ids.block_price, 100000)
        self.assertEqual(session.teacher_amount, 300000)
        self.assertEqual(session.attendee_ids.charge_amount, 150000)

    def test_each_office_value_converts_directly_for_student_and_teacher(self):
        session = self.session()
        for value, amount in [(0,0), (.5,100000), (.75,150000), (1,200000), (1.5,300000), (.37,74000)]:
            session.write({'student_hours': value, 'teacher_hours': value, 'billing_adjustment_reason': 'Office correction'})
            self.assertEqual(session.student_amount, amount)
            self.assertEqual(session.attendee_ids.charge_amount, amount)
            self.assertEqual(session.teacher_amount, amount)

    def test_fixed_rule_migration_preserves_historical_locked_money(self):
        session = self.session(student_hours=1, teacher_hours=.5)
        period = self.env['edu.payroll.period'].create({'date_from': '2049-10-01'})
        period.action_lock()
        self.env.flush_all()
        # Simulate an already-locked historical snapshot made under an older agreement.
        self.env.cr.execute('UPDATE edu_session SET teacher_rate=300000, teacher_amount=150000 WHERE id=%s', [session.id])
        self.env.cr.execute('UPDATE edu_session_attendee SET block_price=75000, charge_amount=150000 WHERE session_id=%s', [session.id])
        self.env.cr.execute('UPDATE edu_payroll_line SET amount=150000 WHERE period_id=%s', [period.id])
        self.env.invalidate_all()
        path = Path(__file__).resolve().parents[1] / 'migrations/17.0.1.18.1/post-migration.py'
        spec = importlib.util.spec_from_file_location('fixed_rule_migration', path)
        migration = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(migration)
        migration.migrate(self.env.cr, '17.0.1.18.0')
        self.env.invalidate_all()
        self.assertEqual(session.teacher_amount, 150000)
        self.assertEqual(session.attendee_ids.charge_amount, 150000)
        self.assertEqual(period.total_amount, 150000)

    def test_upgrade_updates_open_money_without_touching_locked_snapshots(self):
        locked = self.session(teacher_rate=0, student_hours=1, teacher_hours=0.25)
        period = self.env['edu.payroll.period'].create({'date_from': '2049-10-01'})
        period.action_lock()
        before = (locked.student_hours, locked.teacher_hours, locked.teacher_rate,
                  locked.teacher_amount, locked.attendee_ids.charge_amount, period.total_amount)
        opened = self.session(date='2049-11-02', teacher_rate=0, teacher_hours=0.75)
        draft = self.env['edu.payroll.period'].create({'date_from': '2049-11-01'})
        path = Path(__file__).resolve().parents[1] / 'migrations/17.0.1.18.0/post-migration.py'
        spec = importlib.util.spec_from_file_location('factor_migration', path)
        migration = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(migration)
        migration.migrate(self.env.cr, '17.0.1.17.4')
        self.env.invalidate_all()
        self.assertEqual((locked.student_hours, locked.teacher_hours, locked.teacher_rate,
                          locked.teacher_amount, locked.attendee_ids.charge_amount, period.total_amount), before)
        self.assertEqual(opened.teacher_amount, 150000)
        self.assertEqual(draft.total_amount, 150000)
        self.assertEqual((period.state, draft.state), ('locked', 'open'))

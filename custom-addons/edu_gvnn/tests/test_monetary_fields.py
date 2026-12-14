from odoo import fields
from odoo.exceptions import AccessError, ValidationError
from odoo.tests import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestMonetaryFields(TransactionCase):
    def test_financial_fields_use_vnd_and_native_monetary(self):
        expected = {
            'edu.student': ['opening_balance', 'total_paid', 'learned_amount', 'balance', 'planned_amount', 'forecast_balance'],
            'edu.session': ['student_amount', 'teacher_rate', 'teacher_amount'],
            'edu.session.attendee': ['block_price', 'charge_amount'],
            'edu.tuition.payment': ['block_price', 'gross_amount', 'discount_amount', 'amount'],
            'edu.other.expense': ['amount'], 'edu.payroll.period': ['total_amount'],
            'edu.payroll.line': ['amount', 'agency_amount', 'diff_amount', 'rate_end_month'],
            'edu.teacher.rate': ['rate', 'rate_pair', 'rate_testing'],
            'edu.report.finance': ['income', 'refund', 'revenue', 'salary', 'other_expense', 'total_cost', 'cash_flow', 'profit']}
        for model, names in expected.items():
            record = self.env[model].new({})
            self.assertEqual(record.currency_id, self.env.ref('base.VND'))
            for name in names:
                self.assertEqual(record._fields[name].type, 'monetary', (model, name))
        self.assertEqual(self.env['edu.session']._fields['student_hours'].type, 'float')

    def test_settings_monetary_values_round_trip_config_parameters(self):
        params = self.env['ir.config_parameter'].sudo()
        params.set_param('edu_gvnn.fee_low_threshold', 345000)
        params.set_param('edu_gvnn.block_price', 100000)
        model = self.env['res.config.settings']
        self.assertEqual(model._fields['edu_fee_low_threshold'].type, 'monetary')
        self.assertEqual(model.get_values()['edu_fee_low_threshold'], 345000)
        settings = model.create({'edu_fee_low_threshold': 250000, 'edu_block_price': 100000})
        settings.set_values()
        self.assertEqual(float(params.get_param('edu_gvnn.fee_low_threshold')), 250000)
        self.assertEqual(model.get_values()['edu_fee_low_threshold'], 250000)

    def test_native_currency_rounding_and_payment_math(self):
        student = self.env['edu.student'].create({'name_vi': 'Monetary Payment Student'})
        payment = self.env['edu.tuition.payment'].create({'student_id': student.id,
            'gross_amount': 2000000, 'discount_amount': 100000})
        self.assertEqual(payment.amount, 1900000)
        self.assertEqual(student.balance, 1900000)
        self.assertEqual(payment.currency_id.name, 'VND')
        refund = self.env['edu.tuition.payment'].create({'student_id': student.id,
            'gross_amount': 100000, 'payment_type': 'refund'})
        self.assertEqual(refund.amount, -100000)
        self.assertEqual(student.balance, 1800000)

    def test_sql_finance_view_still_matches_payment(self):
        student = self.env['edu.student'].create({'name_vi': 'Monetary Finance Student'})
        payment = self.env['edu.tuition.payment'].create({'student_id': student.id,
            'date': '2061-01-01', 'gross_amount': 123456})
        self.env.flush_all()
        self.env.cr.execute("SELECT sum(income) FROM edu_report_finance WHERE source='income' AND date='2061-01-01'")
        self.assertEqual(float(self.env.cr.fetchone()[0]), payment.amount)

    def test_finance_report_combines_collections_and_calculates_accrual_profit(self):
        student = self.env['edu.student'].create({'name_vi': 'Finance History Student'})
        history = self.env['edu.tuition.collection.history'].create({
            'student_id': student.id, 'source_student_code': 'FIN01', 'source_student_name': student.name,
            'month': '2061-02-01', 'coverage_through': '2061-02-08', 'amount': 500000, 'source_ref': 'B2',
        })
        history.copy({'student_id': False, 'source_student_code': 'FIN02', 'source_ref': 'B3', 'amount': 100000})
        self.env['edu.tuition.payment'].create([
            {'student_id': student.id, 'date': '2061-02-08', 'gross_amount': 500000},
            {'student_id': student.id, 'date': '2061-02-09', 'gross_amount': 200000},
            {'student_id': student.id, 'date': '2061-02-10', 'gross_amount': 25000, 'payment_type': 'refund'},
        ])
        teacher = self.env['edu.teacher'].create({'name': 'Finance Report Teacher'})
        self.env['edu.teacher.rate'].create({'teacher_id': teacher.id, 'date_from': '2061-01-01', 'rate': 120000})
        self.env['edu.session'].create({
            'teacher_id': teacher.id, 'date': '2061-02-11', 'student_hours': .5, 'teacher_hours': .5,
            'attendee_ids': [fields.Command.create({'student_id': student.id})],
        }).action_confirm_taught()
        self.env['edu.other.expense'].create({
            'name': 'Finance Test Software', 'date': '2061-02-12', 'amount': 10000,
            'category_id': self.env.ref('edu_gvnn.expense_category_software').id,
        })
        self.env.flush_all()
        measures = ['income', 'refund', 'revenue', 'salary', 'other_expense', 'total_cost', 'profit', 'cash_flow']
        result = self.env['edu.report.finance'].read_group(
            [('date', '>=', '2061-02-01'), ('date', '<', '2061-03-01')], measures, ['date:month'])[0]
        self.assertEqual([result[key] for key in measures],
                         [800000, 25000, 100000, 60000, 10000, 70000, 30000, 705000])

    def test_finance_history_partitions_a_month_without_double_counting(self):
        self.env['edu.finance.month.history'].create({
            'month': '2061-09-01', 'coverage_through': '2061-09-27',
            'revenue': 600000, 'salary': 250000, 'source_note': 'Historical month test',
        })
        student = self.env['edu.student'].create({'name_vi': 'Finance Cutover Student'})
        teacher = self.env['edu.teacher'].create({'name': 'Finance Cutover Teacher'})
        self.env['edu.teacher.rate'].create({
            'teacher_id': teacher.id, 'date_from': '2061-01-01', 'rate': 120000,
        })
        for day in (27, 28):
            self.env['edu.session'].create({
                'teacher_id': teacher.id, 'date': '2061-09-%s' % day,
                'student_hours': .5, 'teacher_hours': .5,
                'attendee_ids': [fields.Command.create({'student_id': student.id})],
            }).action_confirm_taught()
        self.env.flush_all()
        measures = ['revenue', 'salary', 'total_cost', 'after_salary', 'profit']
        result = self.env['edu.report.finance'].read_group(
            [('date', '>=', '2061-09-01'), ('date', '<', '2061-10-01')], measures, [])[0]
        self.assertEqual([result[key] for key in measures], [700000, 310000, 310000, 390000, False])

        report = self.env['edu.report.finance']
        dashboard = report.get_finance_dashboard(2061, 9)
        summary = dashboard['summary']
        self.assertEqual((summary['revenue'], summary['salary'], summary['after_salary']), (700000, 310000, 390000))
        self.assertTrue(summary['historical'])
        self.assertIsNone(summary['profit'])
        self.assertEqual(len(dashboard['months']), 12)
        self.assertFalse(report.get_finance_dashboard(2061, 10)['summary']['has_data'])
        detail = report.open_finance_dashboard_details(2061, 9)
        self.assertEqual(detail['domain'], [('date', '>=', '2061-09-01'), ('date', '<', '2061-10-01')])
        self.assertEqual(detail['views'][0][1], 'tree')
        with self.assertRaises(ValidationError):
            report.get_finance_dashboard(2061, 13)
        staff = self.env['res.users'].with_context(no_reset_password=True).create({
            'name': 'Finance dashboard staff', 'login': 'finance-dashboard-staff',
            'groups_id': [fields.Command.set(self.env.ref('edu_gvnn.group_edu_staff').ids)],
        })
        with self.assertRaises(AccessError):
            report.with_user(staff).get_finance_dashboard(2061, 9)
        with self.assertRaises(AccessError):
            report.with_user(staff).open_finance_dashboard_details(2061, 9)

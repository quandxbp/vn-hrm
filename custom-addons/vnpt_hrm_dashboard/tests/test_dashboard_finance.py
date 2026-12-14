from odoo import fields
from odoo.tests import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestDashboardFinance(TransactionCase):
    def test_cash_flow_subtracts_refunds_and_expenses(self):
        Dashboard = self.env['edu.dashboard']
        before = Dashboard._finance()
        today = fields.Date.context_today(Dashboard)
        student = self.env['edu.student'].create({'name_vi': 'Dashboard Finance Student'})
        self.env['edu.tuition.payment'].create([
            {'student_id': student.id, 'date': today, 'gross_amount': 500000},
            {'student_id': student.id, 'date': today, 'gross_amount': 120000, 'payment_type': 'refund'},
        ])
        self.env['edu.other.expense'].create({
            'name': 'Dashboard Finance Expense', 'date': today, 'amount': 30000,
            'category_id': self.env.ref('edu_gvnn.expense_category_software').id,
        })
        after = Dashboard._finance()
        changes = {key: float(after[key]) - float(before[key]) for key in ('income', 'cost', 'cash_flow')}
        self.assertEqual(changes, {'income': 500000, 'cost': 30000, 'cash_flow': 350000})
        # The card and the last column of the monthly chart use the same definition.
        month = float(after['months'][-1]['flow']) - float(before['months'][-1]['flow'])
        self.assertEqual(month, changes['cash_flow'])

from odoo.tests import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestFeeWarning(TransactionCase):
    def setUp(self):
        super().setUp()
        self.params = self.env['ir.config_parameter'].sudo()
        self.params.set_param('edu_gvnn.fee_low_threshold', 300000)

    def test_fixed_negative_rule_and_zero_boundary(self):
        # Even a stale parameter from an earlier install must have no effect.
        self.params.set_param('edu_gvnn.fee_out_threshold', 999999)
        student = self.env['edu.student'].create({'name_vi': 'Fixed Fee Warning'})
        for balance, warning in [(-.01, 'out'), (0, 'out'), (.5, 'low'), (299999, 'low'), (300000, False)]:
            student.opening_balance = balance
            self.assertEqual(student.fee_warning, warning)

    def test_negative_balance_warns_even_with_low_threshold_disabled(self):
        self.params.set_param('edu_gvnn.fee_out_threshold', -1000000)
        self.params.set_param('edu_gvnn.fee_low_threshold', 0)
        student = self.env['edu.student'].create({'name_vi': 'Negative Fee Warning', 'opening_balance': -1})
        self.assertEqual(student.fee_warning, 'out')
        student.opening_balance = 0
        self.assertEqual(student.fee_warning, 'out')

    def test_stopped_student_does_not_warn(self):
        student = self.env['edu.student'].create({'name_vi': 'Stopped Fee Warning',
                                                'state': 'stopped', 'opening_balance': -100000})
        self.assertFalse(student.fee_warning)

from unittest.mock import patch

from odoo import fields
from odoo.exceptions import AccessError
from odoo.tests import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestAiBillingSuggestion(TransactionCase):
    def setUp(self):
        super().setUp()
        self.network = patch('odoo.addons.edu_session_review.models.review.requests.request',
                             side_effect=AssertionError('No provider request allowed'))
        self.network.start()
        self.addCleanup(self.network.stop)
        self.teacher = self.env['edu.teacher'].create({'name': 'AI SUGGESTION TEACHER'})
        self.env['edu.teacher.rate'].create({'teacher_id': self.teacher.id, 'date_from': '2052-01-01',
                                            'rate': 115000, 'rate_pair': 135000, 'rate_testing': 135000})
        students = self.env['edu.student'].create([{'name_vi': 'Suggestion One'}, {'name_vi': 'Suggestion Two'}])
        self.session = self.env['edu.session'].create({
            'date': '2052-02-01', 'teacher_id': self.teacher.id, 'time_start': 20, 'time_end': 20.5, 'state': 'done',
            'attendee_ids': [fields.Command.create({'student_id': student.id}) for student in students]})
        self.review = self.env['edu.session.review'].create({
            'session_id': self.session.id, 'model_name': 'test', 'state': 'done',
            'source_signature': self.session._review_signature(), 'prompt_version': '2.1',
            'roster_snapshot': self.session._review_roster(), 'planned_minutes': 30,
            'sufficient_data': True, 'total_minutes': 30, 'teaching_minutes': 24})

    def refresh_source(self):
        self.review.source_signature = self.session._review_signature()

    def test_short_lesson_uses_initial_factors_and_existing_prices(self):
        self.assertTrue(self.session.ai_billing_ready and self.session.ai_billing_reduced)
        self.assertEqual((self.session.ai_billing_student_hours, self.session.ai_billing_teacher_hours), (.4, .4))
        self.assertEqual((self.session.ai_billing_student_amount, self.session.ai_billing_teacher_amount), (80000, 54000))
        self.assertEqual((self.session.ai_billing_student_reduction, self.session.ai_billing_teacher_reduction), (20000, 13500))
        self.session.write({'student_hours': .3, 'teacher_hours': .2, 'billing_adjustment_reason': 'Manual decision'})
        self.assertEqual((self.session.ai_billing_student_hours, self.session.ai_billing_teacher_hours), (.4, .4))

    def test_25_minute_boundary_and_overtime_keep_base(self):
        self.review.teaching_minutes = 24 + 59 / 60
        self.assertTrue(self.session.ai_billing_reduced)
        for minutes in (25, 26, 30, 40):
            self.review.teaching_minutes = minutes
            self.assertFalse(self.session.ai_billing_reduced)
            self.assertEqual(self.session.ai_billing_teacher_hours, .5)
            self.assertEqual(self.session.ai_billing_teacher_reduction, 0)

    def test_60_minute_boundary_and_ratio_use_schedule_not_video(self):
        self.session.time_end = 21
        self.refresh_source()
        self.review.write({'planned_minutes': 60, 'total_minutes': 80, 'teaching_minutes': 48})
        self.assertEqual(self.session.ai_billing_teacher_hours, .4)
        self.review.teaching_minutes = 50
        self.assertFalse(self.session.ai_billing_reduced)
        self.assertEqual(self.session.ai_billing_teacher_hours, .5)

    def test_rounding_to_tenths_and_matching_money(self):
        self.review.teaching_minutes = 21 + 32 / 60
        self.assertEqual(self.session.ai_billing_teacher_hours, .4)
        self.assertEqual(self.session.ai_billing_student_amount, 80000)
        self.assertEqual(self.session.ai_billing_teacher_amount, 54000)
        self.review.teaching_minutes = 21
        self.assertEqual(self.session.ai_billing_teacher_hours, .4)  # 0.35 rounds half-up
        self.review.teaching_minutes = 14
        self.assertEqual(self.session.ai_billing_teacher_hours, .2)
        self.assertEqual(self.session.ai_billing_teacher_amount, 27000)
        self.review.teaching_minutes = 0
        self.assertTrue(self.session.ai_billing_ready)
        self.assertEqual(self.session.ai_billing_teacher_amount, 0)

    def test_rounding_never_increases_small_or_irregular_original_factors(self):
        self.session.write({'student_hours_base': .22, 'teacher_hours_base': .08,
                            'billing_adjustment_reason': 'Correct legacy plan'})
        self.assertEqual(self.session.ai_billing_student_hours, .2)
        self.assertEqual(self.session.ai_billing_teacher_hours, 0)
        self.assertLessEqual(self.session.ai_billing_teacher_hours, self.session.teacher_hours_base)

    def test_sufficient_duration_keeps_irregular_base_without_rounding(self):
        self.session.write({'student_hours_base': .37, 'teacher_hours_base': .33,
                            'billing_adjustment_reason': 'Correct legacy plan'})
        self.review.teaching_minutes = 25
        self.assertEqual(self.session.ai_billing_student_hours, .37)
        self.assertEqual(self.session.ai_billing_teacher_hours, .33)
        self.assertEqual(self.session.ai_billing_student_amount, 74000)
        self.assertEqual(self.session.ai_billing_teacher_amount, 44550)
        self.session.write({'student_hours_base': 1 / 3, 'teacher_hours_base': 5 / 12,
                            'billing_adjustment_reason': 'Keep precise historical plan'})
        self.assertEqual(self.session.ai_billing_student_hours, self.session.student_hours_base)
        self.assertEqual(self.session.ai_billing_teacher_hours, self.session.teacher_hours_base)

    def test_stale_incomplete_failed_and_unsupported_do_not_suggest(self):
        self.review.source_signature = 'stale'
        self.assertFalse(self.session.ai_billing_ready)
        self.refresh_source()
        self.review.sufficient_data = False
        self.assertFalse(self.session.ai_billing_ready)
        self.review.write({'sufficient_data': True, 'state': 'failed'})
        self.assertFalse(self.session.ai_billing_ready)
        self.review.state = 'done'
        self.session.time_end = 20.75
        self.refresh_source()
        self.assertFalse(self.session.ai_billing_ready)
        self.assertEqual(self.session.ai_billing_teacher_amount, 0)

    def test_attendance_and_absence_pay_rules_are_preserved(self):
        self.session.attendee_ids[0].present = False
        self.refresh_source()
        self.assertEqual(self.session.teacher_rate, 115000)
        self.assertEqual(self.session.ai_billing_teacher_amount, 46000)
        self.session.attendee_ids[1].present = False
        self.refresh_source()
        self.assertEqual(self.session.ai_billing_student_amount, 0)
        self.assertEqual(self.session.ai_billing_teacher_amount, 0)
        self.session.pay_teacher_when_absent = True
        self.refresh_source()
        self.assertEqual(self.session.teacher_rate, 135000)
        self.assertEqual(self.session.ai_billing_teacher_amount, 54000)
        self.session.state = 'cancel'
        self.refresh_source()
        self.assertEqual(self.session.ai_billing_student_amount, 0)
        self.assertEqual(self.session.ai_billing_teacher_amount, 54000)

    def test_missing_teacher_rate_is_not_presented_as_valid_zero_pay(self):
        self.session.teacher_rate = 0
        self.assertTrue(self.session.ai_billing_teacher_rate_missing)
        self.assertEqual(self.session.ai_billing_student_amount, 80000)

    def test_staff_get_factors_but_no_money_or_private_ai_fields(self):
        staff = self.env['res.users'].with_context(no_reset_password=True).create({
            'name': 'AI Suggestion Staff', 'login': 'ai-suggestion-staff',
            'groups_id': [fields.Command.set(self.env.ref('edu_gvnn.group_edu_staff').ids)]})
        session = self.session.with_user(staff)
        self.assertEqual(session.ai_billing_teacher_hours, .4)
        self.assertTrue(session.ai_billing_ready)
        for name in ('ai_billing_teacher_amount', 'ai_billing_student_amount', 'ai_review_id'):
            self.assertNotIn(name, session.fields_get())
            with self.assertRaises(AccessError):
                session.read([name])

    def test_reading_suggestions_never_writes_money_or_creates_inference(self):
        before = self.session.read(['student_hours', 'teacher_hours', 'teacher_amount',
                                    'billing_adjustment_reason', 'write_date'])
        reviews = self.env['edu.session.review'].search_count([])
        self.session.read(['ai_billing_student_hours', 'ai_billing_teacher_amount', 'ai_billing_note'])
        self.assertEqual(before, self.session.read(['student_hours', 'teacher_hours', 'teacher_amount',
                                                    'billing_adjustment_reason', 'write_date']))
        self.assertEqual(self.env['edu.session.review'].search_count([]), reviews)

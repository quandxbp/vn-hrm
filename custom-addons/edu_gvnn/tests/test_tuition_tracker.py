import base64
import io
import json
import zipfile
from datetime import date
from unittest.mock import patch

from lxml import etree

from odoo import fields
from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.tests import Form, TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestTuitionTracker(TransactionCase):
    def setUp(self):
        super().setUp()
        self.student = self.env['edu.student'].create({'name_vi': 'Tracker Student',
            'opening_date': '2062-11-01', 'opening_balance': 500000})
        self.teacher = self.env['edu.teacher'].create({'name': 'Tracker Teacher'})
        self.env['edu.teacher.rate'].create({'teacher_id': self.teacher.id, 'date_from': '2060-01-01', 'rate': 100000})

    def payment(self, amount, date='2062-11-03', **values):
        return self.env['edu.tuition.payment'].create({'student_id': self.student.id,
            'date': date, 'gross_amount': amount, **values})

    def lesson(self, **values):
        return self.env['edu.session'].create({'teacher_id': self.teacher.id, 'date': '2062-11-04',
            'student_hours': .5, 'attendee_ids': [fields.Command.create({'student_id': self.student.id})], **values})

    def report(self, **values):
        result = self.env['edu.tuition.tracker'].create({'year': 2062, 'month': '11',
            'student_state': 'all', 'student_ids': [fields.Command.set(self.student.ids)], **values})
        result.action_refresh()
        return result

    def dashboard(self, scope='all'):
        with patch('odoo.fields.Date.context_today', return_value=date(2062, 11, 15)):
            return self.env['edu.tuition.tracker'].get_dashboard_data(scope)

    def dashboard_row(self):
        return next(row for row in self.dashboard()['rows'] if row['id'] == self.student.id)

    def test_dashboard_excludes_future_receipts_and_confirmed_lessons(self):
        self.payment(200000, date='2062-11-15')
        self.payment(900000, date='2062-11-16')
        self.lesson(date='2062-11-15').action_confirm_taught()
        self.lesson(date='2062-11-16').action_confirm_taught()
        row = self.dashboard_row()
        self.assertEqual((row['received'], row['learned'], row['balance']), (200000, 100000, 600000))

    def test_dashboard_rollforward_refund_and_planned_absent_exclusion(self):
        self.student.opening_date = '2062-10-01'
        self.payment(200000, date='2062-10-25')
        self.payment(50000, payment_type='refund')
        self.lesson()
        absent = self.lesson(date='2062-11-05')
        absent.attendee_ids.present = False
        absent.action_confirm_taught()
        self.assertEqual((self.dashboard_row()['balance'], self.dashboard_row()['learned']), (650000, 0))

    def test_dashboard_zero_low_unknown_and_stopped(self):
        self.student.opening_balance = 0
        self.assertEqual(self.dashboard_row()['status'], 'out')
        self.student.opening_balance = 100000
        self.assertEqual(self.dashboard_row()['status'], 'low')
        self.student.opening_balance = 300000
        self.assertEqual(self.dashboard_row()['status'], 'healthy')
        self.student.opening_date = False
        row = self.dashboard_row()
        self.assertEqual(row['status'], 'unknown')
        self.assertIsNone(row['balance'])
        self.student.write({'opening_date': '2062-11-01', 'state': 'stopped'})
        self.assertEqual(self.dashboard_row()['status'], 'stopped')
        self.assertNotIn(self.student.id, [r['id'] for r in self.dashboard('studying')['rows']])

    def test_dashboard_future_opening_is_unknown(self):
        self.student.opening_date = '2062-11-16'
        self.assertEqual(self.dashboard_row()['status'], 'unknown')
        self.assertIsNone(self.dashboard_row()['balance'])

    def test_dashboard_trend_matches_current_month_and_no_source_writes(self):
        self.payment(200000)
        self.lesson().action_confirm_taught()
        before = (self.student.write_date, self.student.balance,
                  self.env['edu.tuition.payment'].search_count([]), self.env['edu.tuition.tracker'].search_count([]))
        result = self.dashboard()
        self.assertEqual(len(result['trend']), 15)
        self.assertEqual(sum(d['received'] for d in result['trend']), result['summary']['received'])
        self.assertEqual(sum(d['learned'] for d in result['trend']), result['summary']['learned'])
        self.assertEqual(result['latest_lesson'], '04/11/2062')
        self.assertEqual(before, (self.student.write_date, self.student.balance,
            self.env['edu.tuition.payment'].search_count([]), self.env['edu.tuition.tracker'].search_count([])))

    def test_dashboard_details_cutoff_and_calendar_reports_remain_separate(self):
        self.payment(200000)
        future = self.payment(900000, date='2062-11-16')
        model = self.env['edu.tuition.tracker']
        with patch('odoo.fields.Date.context_today', return_value=date(2062, 11, 15)):
            action = model.dashboard_open_details(self.student.id)
            payment_action = model.dashboard_open_payment(self.student.id)
            monthly = model.dashboard_open_report('month')
        line = self.env['edu.tuition.tracker.line'].browse(action['res_id'])
        self.assertEqual(line.closing_amount, 700000)
        self.assertNotIn(future, line.payment_ids)
        self.assertIn('15/11/2062', line.period_label)
        self.assertIn(('date', '<=', date(2062, 11, 15)), line.action_view_month(11)['domain'])
        self.assertEqual(payment_action['target'], 'new')
        self.assertFalse(model.browse(monthly['res_id']).as_of_date)
        with self.assertRaises(ValidationError):
            model.get_dashboard_data('invalid')

    def test_dashboard_denies_non_staff(self):
        user = self.env['res.users'].create({'name': 'Dashboard restricted', 'login': 'tuition-dashboard-restricted',
            'groups_id': [fields.Command.set([self.env.ref('base.group_user').id])]})
        with self.assertRaises(AccessError):
            self.env['edu.tuition.tracker'].with_user(user).get_dashboard_data()

    def test_payment_actions_have_explicit_form_and_student_defaults(self):
        actions = [self.student.action_new_payment(),
                   self.env['edu.tuition.tracker'].dashboard_open_payment(self.student.id),
                   self.report().line_ids.action_new_payment()]
        expected_view = self.env.ref('edu_gvnn.view_edu_tuition_payment_form').id
        count = self.env['edu.tuition.payment'].search_count([])
        for action in actions:
            self.assertIs(type(action['context']['default_student_id']), int)
            self.assertEqual(action['context']['default_student_id'], self.student.id)
            json.dumps(action)
            self.assertEqual(action['views'], [(expected_view, 'form')])
            payment_model = self.env['edu.tuition.payment'].with_context(**action['context'])
            form = Form(payment_model, view=expected_view)
            self.assertEqual(form.student_id, self.student)
            self.assertEqual(form.payment_type, 'payment')
            self.assertEqual(form.currency_id, self.env.ref('base.VND'))
        self.assertEqual(self.env['edu.tuition.payment'].search_count([]), count)

    def test_multiple_receipts_refund_and_confirmed_tuition(self):
        self.payment(200000)
        self.payment(300000, date='2062-11-05')
        self.payment(50000, payment_type='refund')
        lesson = self.lesson()
        report = self.report()
        line = report.line_ids
        self.assertEqual((line.opening_amount, line.month_11, line.refund_amount, line.learned_amount,
                          line.closing_amount), (500000, 500000, 50000, 0, 950000))
        lesson.action_confirm_taught()
        report.action_refresh()
        self.assertEqual((report.line_ids.learned_amount, report.line_ids.closing_amount), (100000, 850000))
        lesson.attendee_ids.present = False
        report.action_refresh()
        self.assertEqual(report.line_ids.closing_amount, 950000)

    def test_partial_coverage_and_no_double_count_before_opening_date(self):
        self.payment(999000, date='2062-10-01')
        report = self.report()
        self.assertEqual(report.line_ids.coverage_month, 11)
        self.assertEqual(report.line_ids.opening_amount, 500000)
        self.assertEqual(report.line_ids.received_amount, 0)
        report.write({'year': 2061})
        report.action_refresh()
        self.assertFalse(report.line_ids.has_period_data)
        self.assertFalse(report.line_ids.fee_warning)

    def test_previous_year_rollforward_and_month_end_cutoff(self):
        self.student.opening_date = '2061-01-01'
        self.payment(200000, date='2061-12-31')
        self.payment(100000, date='2062-01-01')
        self.payment(80000, date='2062-02-01')
        report = self.report(month='1')
        self.assertEqual((report.line_ids.opening_amount, report.line_ids.month_01,
                          report.line_ids.closing_amount), (700000, 100000, 800000))

    def test_unknown_opening_date_is_not_a_zero_balance(self):
        self.student.opening_date = False
        report = self.report()
        self.assertFalse(report.line_ids.has_period_data)
        self.assertIn('ngày đầu kỳ', report.line_ids.data_note)

    def test_first_activity_can_start_zero_opening_student(self):
        self.student.write({'opening_date': False, 'opening_balance': 0})
        self.payment(120000)
        report = self.report()
        self.assertEqual(str(report.line_ids.coverage_start), '2062-11-03')
        self.assertEqual(report.line_ids.closing_amount, 120000)

    def test_warning_filters_and_stopped_student(self):
        self.student.opening_balance = 0
        report = self.report(warning_filter='out')
        self.assertEqual(report.line_ids.fee_warning, 'out')
        self.student.state = 'stopped'
        report.action_refresh()
        self.assertFalse(report.line_ids)

    def test_filter_changes_require_refresh_before_drilldown_or_export(self):
        report = self.report()
        report.month = '12'
        self.assertTrue(report.needs_refresh)
        with self.assertRaises(UserError):
            report.action_export()
        with self.assertRaises(UserError):
            report.line_ids.action_view_month(11)
        report.action_refresh()
        self.assertFalse(report.needs_refresh)

    def test_drilldown_month_and_new_payment_context(self):
        line = self.report().line_ids
        action = line.action_view_month(11)
        self.assertIn(('payment_type', '=', 'payment'), action['domain'])
        self.assertIn(('date', '>=', fields.Date.to_date('2062-11-01')), action['domain'])
        self.assertEqual(action['context']['default_student_id'], self.student.id)
        with self.assertRaises(UserError):
            line.action_view_month(10)
        with self.assertRaises(UserError):
            line.action_view_month(12)
        action = line.action_new_payment()
        self.assertEqual(action['target'], 'new')
        self.assertEqual(action['context']['default_student_id'], self.student.id)
        self.assertNotIn('default_date', action['context'])

    def test_year_and_month_report_merge_excel_collections_without_changing_balance(self):
        History = self.env['edu.tuition.collection.history']
        History.create([
            {'source_student_code': 'HIST01', 'source_student_name': self.student.name,
             'student_id': self.student.id, 'month': '2062-10-01', 'coverage_through': '2062-10-31',
             'amount': 300000, 'source_ref': 'AB10'},
            {'source_student_code': 'HIST01', 'source_student_name': self.student.name,
             'student_id': self.student.id, 'month': '2062-11-01', 'coverage_through': '2062-11-08',
             'amount': 900000, 'source_ref': 'AC10'},
        ])
        self.payment(100000)
        self.payment(200000, date='2062-11-09')
        report = self.report(display_mode='year')
        line = report.line_ids
        self.assertEqual((line.month_10, line.month_11, line.received_amount), (300000, 1100000, 1400000))
        self.assertEqual(line.closing_amount, self.student.balance)
        detail = line.action_view_month(11)
        november = self.env['edu.tuition.tracker.line'].browse(detail['res_id'])
        self.assertEqual(november.received_amount, 1100000)
        self.assertEqual(november.history_ids.mapped('source_ref'), ['AC10'])
        october = self.report(month='10').line_ids
        self.assertTrue(october.has_history)
        self.assertFalse(october.has_period_data)
        self.assertEqual(october.received_amount, 300000)

    def test_all_scope_displays_excel_only_student_in_the_year_report(self):
        history = self.env['edu.tuition.collection.history'].create({
            'source_student_code': 'ORPHAN', 'source_student_name': 'Excel Only', 'month': '2062-01-01',
            'coverage_through': '2062-01-31', 'amount': 500000, 'source_ref': 'S4'})
        report = self.report(display_mode='year', student_ids=[fields.Command.clear()])
        line = report.line_ids.filtered(lambda r: r.history_ids == history)
        self.assertEqual(line.student_name, 'Excel Only')
        self.assertEqual(line.student_code, 'ORPHAN')
        self.assertEqual(line.month_01, 500000)
        self.assertFalse(line.has_period_data)
        self.assertFalse(line.payment_button)
        self.assertEqual(line.action_view_month(1)['domain'], [('id','in',history.ids)])
        with self.assertRaises(UserError):
            line.action_new_payment()

    def test_export_has_blank_unknown_months_and_cached_totals(self):
        self.payment(200000, import_key='excel-tonghop-opening-tracker-test')
        report = self.report(display_mode='year')
        report.action_export()
        with zipfile.ZipFile(io.BytesIO(base64.b64decode(report.export_file))) as archive:
            sheet = etree.fromstring(archive.read('xl/worksheets/sheet1.xml'))
        def number(cell):
            value = sheet.xpath("//*[local-name()='c'][@r='%s']/*[local-name()='v']/text()" % cell)
            return float(value[0]) if value else None
        self.assertIsNone(number('E5'))
        self.assertEqual(number('O5'), 200000)
        self.assertEqual(number('D6'), 500000)
        self.assertEqual(number('O6'), 200000)
        self.assertIn('Thu gộp Excel', report.line_ids.data_note)

    def test_month_mode_carries_prior_month_and_only_counts_current_month(self):
        self.student.opening_date = '2062-10-01'
        self.payment(300000, date='2062-10-03')
        self.lesson(date='2062-10-04', state='done')
        receipt = self.payment(200000)
        lesson = self.lesson(state='done')
        report = self.report()
        line = report.line_ids
        self.assertEqual(report.display_mode, 'month')
        self.assertEqual((line.opening_amount, line.received_amount, line.learned_amount,
                          line.closing_amount), (700000, 200000, 100000, 800000))
        self.assertEqual(line.payment_ids, receipt)
        self.assertEqual(line.attendance_ids, lesson.attendee_ids)
        self.assertEqual(str(line.coverage_start), '2062-11-01')

    def test_year_summary_is_separate_and_preserves_student_filters(self):
        self.student.opening_date = '2062-10-01'
        self.payment(300000, date='2062-10-03')
        self.payment(200000)
        monthly = self.report()
        action = monthly.action_open_year()
        annual = self.env['edu.tuition.tracker'].browse(action['res_id'])
        self.assertEqual((annual.display_mode, annual.month), ('year', '12'))
        self.assertEqual(annual.student_ids, monthly.student_ids)
        self.assertEqual((annual.line_ids.month_10, annual.line_ids.month_11,
                          annual.line_ids.received_amount), (300000, 200000, 500000))
        self.assertEqual(monthly.display_mode, 'month')
        self.assertEqual(monthly.line_ids.received_amount, 200000)

    def test_detail_dialog_reconciles_refund_and_only_includes_eligible_sessions(self):
        receipt = self.payment(200000)
        refund = self.payment(50000, payment_type='refund')
        taught = self.lesson(state='done')
        self.lesson(date='2062-11-05')
        self.lesson(date='2062-11-06', state='cancel')
        absent = self.lesson(date='2062-11-07', state='done')
        absent.attendee_ids.present = False
        report = self.report()
        line = report.line_ids
        self.assertEqual(set(line.payment_ids.ids), {receipt.id, refund.id})
        self.assertEqual(line.attendance_ids, taught.attendee_ids)
        self.assertEqual(line.opening_amount + line.received_amount - line.refund_amount
                         - line.learned_amount + line.rounding_adjustment, line.closing_amount)
        action = line.action_details()
        self.assertEqual((action['target'], action['res_id']), ('new', line.id))

    def test_monthly_export_has_no_twelve_month_grid(self):
        self.payment(200000)
        report = self.report()
        report.action_export()
        with zipfile.ZipFile(io.BytesIO(base64.b64decode(report.export_file))) as archive:
            sheet = etree.fromstring(archive.read('xl/worksheets/sheet1.xml'))
        value = sheet.xpath("//*[local-name()='c'][@r='E5']/*[local-name()='v']/text()")
        self.assertEqual(float(value[0]), 200000)
        self.assertIn('-11.xlsx', report.export_filename)

    def test_rounding_difference_is_explicit_and_does_not_change_source(self):
        payment = self.payment(1)
        self.env.flush_all()
        self.env.cr.execute('UPDATE edu_student SET opening_balance=500000.6 WHERE id=%s', [self.student.id])
        self.env.cr.execute('UPDATE edu_tuition_payment SET amount=0.6 WHERE id=%s', [payment.id])
        self.env.invalidate_all()
        report = self.report()
        line = report.line_ids
        self.assertEqual(line.closing_amount, 500001)
        self.assertEqual(line.rounding_adjustment, -1)
        self.assertEqual(self.student.opening_balance, 500000.6)

    def test_report_does_not_modify_financial_records(self):
        self.payment(100000)
        self.lesson(state='done')
        self.env.flush_all()
        def snapshot():
            result = []
            for table in ['edu_student', 'edu_session', 'edu_session_attendee', 'edu_tuition_payment']:
                self.env.cr.execute('SELECT md5(string_agg(row_to_json(t)::text,chr(10) ORDER BY id)) FROM '+table+' t')
                result.append(self.env.cr.fetchone())
            return result
        before = snapshot()
        report = self.report()
        report.action_refresh()
        report.action_export()
        self.env.flush_all()
        self.assertEqual(before, snapshot())

    def test_access_and_invalid_year(self):
        report = self.report()
        staff = self.env['res.users'].with_context(no_reset_password=True).create({'name': 'Tracker Staff',
            'login': 'tracker-staff', 'groups_id': [fields.Command.set(self.env.ref('edu_gvnn.group_edu_staff').ids)]})
        with self.assertRaises(AccessError):
            report.with_user(staff).action_export()
        own_report = self.env['edu.tuition.tracker'].with_user(staff).create({'year': 2062, 'month': '11',
            'student_ids': [fields.Command.set(self.student.ids)]})
        own_report.action_refresh()
        self.assertEqual(own_report.line_ids.closing_amount, 500000)
        with self.assertRaises(ValidationError), self.env.cr.savepoint():
            self.report(year=0)

import base64
import io
import json
import zipfile
from datetime import date
from unittest.mock import patch

from lxml import etree

from odoo import fields
from odoo.exceptions import AccessError, ValidationError
from odoo.tests import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestPayrollDashboard(TransactionCase):
    def setUp(self):
        super().setUp()
        self.model = self.env['edu.payroll.period']
        self.teacher = self.env['edu.teacher'].create({'name': 'Salary Dashboard Teacher'})
        self.env['edu.teacher.rate'].create({'teacher_id': self.teacher.id, 'date_from': '2065-01-01',
            'rate': 115000, 'rate_pair': 135000, 'rate_testing': 190000})
        self.students = self.env['edu.student'].create([{'name_vi': name} for name in ['Salary student A', 'Salary student B']])
        self.weeks = self.env['edu.week'].create([
            {'number': 91001, 'date_from': '2065-10-29', 'date_to': '2065-11-04'},
            {'number': 91002, 'date_from': '2065-11-05', 'date_to': '2065-11-11'},
            {'number': 91003, 'date_from': '2065-11-12', 'date_to': '2065-11-18'}])

    def lesson(self, roster=False, **values):
        return self.env['edu.session'].create({'teacher_id': self.teacher.id, 'date': '2065-11-03',
            'state': 'done', 'student_hours': .5, 'teacher_hours': .5,
            'attendee_ids': [fields.Command.create({'student_id': student.id}) for student in (roster or self.students[:1])],
            **values})

    def data(self, year=2065, month=11, model=False):
        with patch('odoo.fields.Date.context_today', return_value=date(2065, 11, 15)):
            return (model or self.model).get_salary_dashboard(year, month)

    def teacher_row(self, data):
        return next(row for row in data['teachers'] if row['id'] == self.teacher.id)

    def test_totals_use_real_rates_for_single_pair_and_absent_student(self):
        single = self.lesson()
        pair = self.lesson(roster=self.students, date='2065-11-06')
        absent = self.lesson(roster=self.students, date='2065-11-07')
        absent.attendee_ids[-1].present = False
        data = self.data()
        self.assertEqual(data['summary']['amount'], 57500 + 67500 + 57500)
        self.assertEqual(data['summary']['amount'], sum((single | pair | absent).mapped('teacher_amount')))
        self.assertEqual((data['summary']['hours'], data['summary']['count'], data['summary']['teachers']), (1.5, 3, 1))
        json.dumps(data)

    def test_planned_cancelled_unpaid_and_future_dates_do_not_add_salary(self):
        self.lesson(state='planned')
        self.lesson(state='cancel')
        self.lesson(date='2065-11-16')
        self.lesson(date='2065-10-30')
        data = self.data()
        self.assertEqual((data['summary']['scheduled'], data['summary']['count'], data['summary']['amount']), (2, 0, 0))
        self.assertEqual(data['date_to'], '2065-11-15')
        self.assertEqual(data['trend'][-2]['amount'], 57500)

    def test_absence_still_paid_uses_scheduled_roster(self):
        lesson = self.lesson(roster=self.students, state='cancel', pay_teacher_when_absent=True)
        lesson.attendee_ids.write({'present': False})
        data = self.data()
        self.assertEqual(data['summary']['amount'], 67500)
        self.assertEqual(data['summary']['count'], 1)

    def test_speaking_test_uses_separate_rate_and_ignores_agency_amount(self):
        classroom = self.env['edu.class'].create({'name': 'Salary speaking test'})
        self.lesson(session_type='testing', attendee_ids=[], class_ids=[fields.Command.set(classroom.ids)])
        period = self.model.create({'date_from': '2065-11-01'})
        period.action_compute()
        period.line_ids.agency_amount = 9999999
        self.assertEqual(self.data()['summary']['amount'], 95000)

    def test_locked_payroll_preserves_snapshots_and_never_reprices(self):
        session = self.lesson()
        period = self.model.create({'date_from': '2065-11-01'})
        period.action_lock()
        before = (session.teacher_rate, session.teacher_amount, session.paid, period.state, period.line_ids.amount)
        with patch.object(type(self.teacher), '_get_rate', side_effect=AssertionError('Unexpected repricing')):
            data = self.data()
        self.assertEqual(data['summary']['amount'], 57500)
        self.assertEqual(data['period_state'], 'locked')
        self.assertEqual(before, (session.teacher_rate, session.teacher_amount, session.paid, period.state, period.line_ids.amount))
        self.assertNotIn('paid_amount', data)

    def test_missing_rate_is_reported_and_opens_only_payable_sessions(self):
        teacher = self.env['edu.teacher'].create({'name': 'No salary rate'})
        self.lesson(teacher_id=teacher.id)
        self.assertEqual(self.data()['summary']['missing_rate'], 1)
        with patch('odoo.fields.Date.context_today', return_value=date(2065, 11, 15)):
            action = self.model.open_salary_sessions(2065, 11, True)
        self.assertIn(('teacher_rate', '<=', 0), action['domain'])
        self.assertIn(('paid_hours', '>', 0), action['domain'])

    def test_detail_sums_days_weeks_and_clips_week_to_month_without_creating_period(self):
        self.lesson(date='2065-11-01')
        self.lesson(date='2065-11-03')
        self.lesson(date='2065-11-06')
        count = self.model.search_count([])
        with patch('odoo.fields.Date.context_today', return_value=date(2065, 11, 15)):
            action = self.model.open_salary_teacher(2065, 11, self.teacher.id)
        detail = self.env['edu.payroll.stats.detail'].browse(action['res_id'])
        self.assertEqual(action['target'], 'new')
        self.assertEqual(detail.amount, 172500)
        self.assertEqual(sum(detail.day_ids.mapped('amount')), detail.amount)
        self.assertEqual(sum(detail.week_ids.mapped('amount')), detail.amount)
        self.assertEqual(str(detail.week_ids[0].date_from), '2065-11-01')
        self.assertEqual(len(detail.session_ids), 3)
        self.assertEqual(self.model.search_count([]), count)
        self.assertEqual(detail._fields['amount'].type, 'monetary')

    def test_export_numeric_vnd_dates_and_no_financial_writes(self):
        session = self.lesson()
        before = (session.write_date, self.model.search_count([]), self.env['edu.payroll.line'].search_count([]))
        with patch('odoo.fields.Date.context_today', return_value=date(2065, 11, 15)):
            action = self.model.export_salary_dashboard(2065, 11)
        report_id = int(action['url'].split('/')[4])
        report = self.env['edu.payroll.stats.detail'].browse(report_id)
        with zipfile.ZipFile(io.BytesIO(base64.b64decode(report.export_file))) as archive:
            ns = {'s': 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
            sheet = etree.fromstring(archive.read('xl/worksheets/sheet1.xml'))
            self.assertEqual(sheet.xpath("string(//s:c[@r='E5']/s:v)", namespaces=ns), '57500')
            self.assertIn('dd/mm/yyyy', archive.read('xl/styles.xml').decode())
            self.assertIn('₫', archive.read('xl/styles.xml').decode())
        self.assertEqual(before, (session.write_date, self.model.search_count([]), self.env['edu.payroll.line'].search_count([])))

    def test_monthly_cutoff_past_future_and_invalid_period(self):
        self.lesson(date='2065-11-30')
        self.assertEqual(self.data()['summary']['amount'], 0)
        with patch('odoo.fields.Date.context_today', return_value=date(2065, 12, 15)):
            data = self.model.get_salary_dashboard(2065, 11)
        self.assertEqual((data['date_to'], data['summary']['amount']), ('2065-11-30', 57500))
        future = self.data(2065, 12)
        self.assertTrue(future['future'])
        self.assertEqual(future['teachers'], [])
        for year, month in [(0, 11), (2065, 13), ('2065', 11), (2065, True)]:
            with self.assertRaises(ValidationError):
                self.model.get_salary_dashboard(year, month)

    def test_staff_cannot_read_salary_api_detail_export_or_transients(self):
        staff = self.env['res.users'].create({'name': 'Salary dashboard staff', 'login': 'salary-dashboard-staff',
            'groups_id': [fields.Command.set([self.env.ref('edu_gvnn.group_edu_staff').id])]})
        model = self.model.with_user(staff)
        for method, args in [('get_salary_dashboard', (2065, 11)), ('open_salary_teacher', (2065, 11, self.teacher.id)),
                             ('export_salary_dashboard', (2065, 11)), ('open_salary_sessions', (2065, 11))]:
            with self.assertRaises(AccessError):
                getattr(model, method)(*args)
        self.assertFalse(self.env['edu.payroll.stats.detail'].with_user(staff).check_access_rights('read', raise_exception=False))
        self.assertFalse(self.env['edu.payroll.stats.bucket'].with_user(staff).check_access_rights('read', raise_exception=False))

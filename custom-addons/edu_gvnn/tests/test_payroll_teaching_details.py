from lxml import html, etree
from odoo.tests import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestPayrollTeachingDetails(TransactionCase):
    def setUp(self):
        super().setUp()
        self.teacher = self.env['edu.teacher'].create({'name': 'Monthly details teacher'})
        self.other = self.env['edu.teacher'].create({'name': 'Other monthly teacher'})
        for teacher in self.teacher | self.other:
            self.env['edu.teacher.rate'].create({'teacher_id':teacher.id,'date_from':'2056-01-01','rate':200000})
        self.student = self.env['edu.student'].create({'name_vi': 'Monthly details student'})
        self.week1 = self.env['edu.week'].create({
            'number': 9100, 'date_from': '2056-09-28', 'date_to': '2056-10-04'})
        self.week2 = self.env['edu.week'].create({
            'number': 9101, 'date_from': '2056-10-05', 'date_to': '2056-10-11'})
        self.sessions = self.lesson('2056-10-01', .5) | self.lesson('2056-10-01', .75)
        self.cancelled = self.lesson('2056-10-02', .5, state='cancel')
        self.absent = self.lesson('2056-10-03', .5)
        self.absent.attendee_ids.present = False
        self.next_week = self.lesson('2056-10-05', 1)
        self.lesson('2056-09-30', 2)  # Same school week, outside month.
        self.lesson('2056-11-01', 2)
        self.lesson('2056-10-01', 3, teacher_id=self.other.id)
        self.period = self.env['edu.payroll.period'].create({'date_from': '2056-10-01'})
        self.line = self.period.line_ids.filtered(lambda line: line.teacher_id == self.teacher)

    def lesson(self, day, hours, **values):
        return self.env['edu.session'].create({
            'date': day, 'teacher_id': self.teacher.id, 'teacher_hours': hours,
            'time_start': 18, 'time_end': 18.5, 'state': 'done',
            'attendee_ids': [(0, 0, {'student_id': self.student.id})], **values})

    def test_month_day_week_match_payroll_and_include_nonpayable_lessons(self):
        self.assertEqual(self.line.session_ids, self.sessions | self.cancelled | self.absent | self.next_week)
        self.assertEqual(self.line.hours, 2.25)
        self.assertEqual(self.line.amount, 450000)
        daily = html.fromstring(str(self.line.daily_summary))
        rows = daily.xpath('//tbody/tr')
        self.assertEqual([row.xpath('th/text()')[0] for row in rows],
                         ['01/10/2056', '02/10/2056', '03/10/2056', '05/10/2056'])
        self.assertEqual(rows[0].xpath('td/text()')[:2], ['2', '2'])
        self.assertEqual(rows[1].xpath('td/text()')[:2], ['1', '0'])
        self.assertEqual(rows[2].xpath('td/text()')[:2], ['1', '0'])
        weekly = html.fromstring(str(self.line.weekly_summary))
        self.assertEqual(len(weekly.xpath('//tbody/tr')), 2)
        self.assertIn('9100', weekly.xpath('//tbody/tr[1]/th/text()')[0])
        self.assertEqual(weekly.xpath('//tbody/tr[1]/td/text()')[:2], ['4', '2'])
        month = html.fromstring(str(self.line.month_summary))
        self.assertEqual(month.xpath('//div[contains(@class,"edu_payroll_metric ")]/strong/text()')[:2], ['5', '3'])
        for summary in [self.line.daily_summary, self.line.weekly_summary]:
            footer = html.fromstring(str(summary)).xpath('//tfoot/tr/td/text()')
            self.assertEqual(footer[:2], ['5', '3'])

    def test_opening_details_preserves_locked_amounts_and_agency_values(self):
        self.line.write({'agency_hours': 9, 'agency_amount': 12345})
        self.period.action_lock()
        before = self.line.read(['hours', 'amount', 'agency_hours', 'agency_amount'])[0]
        self.line.invalidate_recordset(['session_ids', 'month_summary', 'daily_summary', 'weekly_summary'])
        self.assertTrue(self.line.month_summary)
        self.assertEqual(self.line.read(['hours', 'amount', 'agency_hours', 'agency_amount'])[0], before)
        self.assertTrue(all(self.line.session_ids.mapped('paid')))
        self.assertEqual(sum(self.line.session_ids.mapped('teacher_amount')), self.line.amount)
        self.assertEqual(self.period.state, 'locked')

    def test_row_opens_details_and_session_list_is_readonly(self):
        period = etree.fromstring(self.env['edu.payroll.period'].get_view(
            view_id=self.env.ref('edu_gvnn.view_edu_payroll_period_form').id, view_type='form')['arch'])
        lines = period.xpath('//field[@name="line_ids"]')[0]
        self.assertIn('view_edu_payroll_line_form', lines.get('context'))
        self.assertFalse(lines.xpath('./tree')[0].get('editable'))
        self.assertTrue(lines.xpath('./tree/button[@name="action_view_teaching_details"][@string="Chi tiết"]'))
        action = self.line.action_view_teaching_details()
        self.assertEqual(action['res_id'], self.line.id)
        self.assertEqual(action['res_model'], 'edu.payroll.line')
        self.assertEqual(action['target'], 'new')
        self.assertEqual(action['context']['form_view_initial_mode'], 'readonly')
        self.assertEqual(action['views'], [(self.env.ref('edu_gvnn.view_edu_payroll_line_form').id, 'form')])
        detail = etree.fromstring(self.env['edu.payroll.line'].get_view(
            view_id=self.env.ref('edu_gvnn.view_edu_payroll_line_form').id, view_type='form')['arch'])
        sessions = detail.xpath('//page[@name="teaching_sessions"]/field[@name="session_ids"]')[0]
        self.assertEqual(sessions.get('readonly'), '1')
        self.assertEqual(sessions.get('widget'), 'edu_payroll_sessions')
        self.assertTrue(sessions.xpath('./tree/field[@name="payroll_video_links"][@widget="edu_payroll_video_links"]'))
        button, = sessions.xpath('./tree/button[@name="get_formview_action"]')
        self.assertTrue(button.get('icon') and button.get('help'))
        self.assertFalse(button.get('string'))
        status = sessions.xpath('./tree/field[@name="state"]')[0]
        for tone, state in (('success', 'done'), ('warning', 'planned'), ('danger', 'cancel')):
            self.assertEqual(status.get('decoration-' + tone), "state == '%s'" % state)
        self.assertTrue(detail.xpath('//page[@name="daily_totals"]'))
        self.assertTrue(detail.xpath('//page[@name="weekly_totals"]'))

    def test_video_links_include_valid_recording_parts(self):
        session = self.sessions[0]
        self.assertEqual(session.payroll_video_links, {'drive': [], 'youtube': []})
        first = 'https://drive.google.com/file/d/payroll_video_first/view'
        second = 'https://drive.google.com/file/d/payroll_video_second/view'
        video = 'https://youtu.be/payroll_vid'
        session.write({'google_drive_url': first, 'youtube_url': 'javascript:void(0)'})
        part = self.env['edu.session.recording.part'].create({
            'session_id': session.id, 'number': 2, 'google_drive_url': second, 'youtube_url': video,
        })
        self.assertEqual(session.payroll_video_links, {
            'drive': [{'number': 1, 'url': first}, {'number': 2, 'url': second}],
            'youtube': [{'number': 2, 'url': video}],
        })
        part.youtube_url = False
        self.assertFalse(session.payroll_video_links['youtube'])

from datetime import datetime
from unittest.mock import patch

from lxml import etree
from odoo import fields
from odoo.tests import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestWeekOverview(TransactionCase):
    def setUp(self):
        super().setUp()
        self.week = self.env['edu.week'].create({
            'number': 77801, 'date_from': '2046-01-01', 'date_to': '2046-01-07'})
        self.teacher_a, self.teacher_b = self.env['edu.teacher'].create([
            {'name': 'Overview A'}, {'name': 'Overview B'}])
        self.student_a, self.student_b = self.env['edu.student'].create([
            {'name_vi': 'Overview Student A'}, {'name_vi': 'Overview Student B'}])

    def lesson(self, teacher, **values):
        return self.env['edu.session'].create({
            'date': '2046-01-02', 'teacher_id': teacher.id, 'time_start': 20, 'time_end': 20.5, 'state': 'done',
            'attendee_ids': [fields.Command.create({'student_id': self.student_a.id})], **values})

    def test_totals_teacher_counts_and_attendance_do_not_count_cancelled_rosters(self):
        first = self.lesson(self.teacher_a)
        cancelled = self.lesson(self.teacher_a, state='cancel')
        second = self.lesson(self.teacher_b, time_start=21, time_end=22,
            youtube_url='https://youtu.be/fullvideo12', attendee_ids=[
                fields.Command.create({'student_id': self.student_a.id, 'present': True}),
                fields.Command.create({'student_id': self.student_b.id, 'present': False})])
        data = self.week.overview
        self.assertEqual((self.week.session_count, self.week.taught_count, self.week.cancelled_count), (3, 2, 1))
        self.assertEqual((data['teacher_count'], data['present_students'], data['absent_students']), (2, 2, 1))
        self.assertEqual((data['minutes'], data['missing_youtube']), (90, 1))
        teacher_rows = {row['id']: row for row in data['teachers']}
        self.assertEqual((teacher_rows[self.teacher_a.id]['taught'], teacher_rows[self.teacher_a.id]['cancelled']), (1, 1))
        self.assertEqual((teacher_rows[self.teacher_b.id]['absent_sessions'], teacher_rows[self.teacher_b.id]['absent_students']), (1, 1))
        self.assertEqual(sum(row['total'] for row in data['teachers']), data['total'])
        action = self.week.action_view_sessions(self.teacher_a.id)
        self.assertEqual(set(self.env['edu.session'].search(action['domain']).ids), {first.id, cancelled.id})
        cancelled.state = 'done'
        self.assertEqual((self.week.taught_count, self.week.overview['present_students']), (3, 3))
        second.attendee_ids.filtered(lambda attendee: not attendee.present).write({'present': True})
        self.assertEqual(self.week.overview['absent_students'], 0)

    def test_video_totals_cover_all_parts_and_empty_clock_is_not_thirty_minutes(self):
        lesson = self.lesson(self.teacher_a, time_start=0, time_end=0,
            google_drive_url='https://drive.google.com/file/d/overview_first_12345/view',
            youtube_url='https://youtu.be/fullvideo12')
        self.assertEqual(self.week.overview['minutes'], 0)
        part = self.env['edu.session.recording.part'].create({
            'session_id': lesson.id, 'number': 2,
            'google_drive_url': 'https://drive.google.com/file/d/overview_second_12345/view'})
        self.assertEqual(self.week.overview['missing_youtube'], 1)
        part.youtube_url = 'https://youtu.be/secondvideo'
        self.assertEqual(self.week.overview['missing_youtube'], 0)
        lesson.write({'time_start': 23.5, 'time_end': .25})
        self.assertEqual(self.week.overview['minutes'], 45)
        self.week.action_lock()
        self.assertEqual(self.week.overview['minutes'], 45)

    def test_week_alert_distinguishes_attendance_from_billing_and_planning(self):
        future, pending, absent, unscheduled, cancelled = self.env['edu.student'].create([
            {'name_vi': 'Alert ' + state, 'opening_balance': 500000}
            for state in ('Future', 'Pending', 'Absent', 'Unscheduled', 'Cancelled')
        ])
        self.student_a.opening_balance = 500000
        self.lesson(self.teacher_a, state='done', student_hours=0)
        for student, day, state in [(future, 6, 'planned'), (pending, 2, 'planned'),
                                    (absent, 2, 'done'), (cancelled, 2, 'cancel')]:
            self.lesson(self.teacher_a, date='2046-01-%02d' % day, state=state,
                        attendee_ids=[fields.Command.create({'student_id': student.id, 'present': False})])
        alerts = self.env['edu.week.alert']
        with patch('odoo.fields.Datetime.now', return_value=datetime(2046, 1, 4, 12)):
            by_student = {alert.student_id: alert for alert in alerts._generate(self.week)}
            self.assertEqual([by_student[s].attendance_status for s in
                              (self.student_a, future, pending, absent, unscheduled, cancelled)],
                             ['attended', 'upcoming', 'pending', 'absent', 'unscheduled', 'cancelled'])
            self.assertFalse(by_student[self.student_a].absent)
            self.assertEqual(by_student[self.student_a].hours_n0, 0)
            self.assertTrue(by_student[absent].absent)
            self.assertEqual(by_student[absent].absent_streak, 1)
            self.assertEqual(by_student[unscheduled].priority, 'ok')
            by_student[absent].contact_note = 'Preserve contact'
        with patch('odoo.fields.Datetime.now', return_value=datetime(2046, 1, 8, 12)):
            alerts._generate(self.week)
        self.assertEqual(by_student[absent].absent_streak, 1)
        self.assertEqual(by_student[unscheduled].absent_streak, 0)
        self.assertEqual(by_student[absent].contact_note, 'Preserve contact')

    def test_week_alert_counts_cancelled_roster_and_resolved_current_week(self):
        for number, start, end in [(77800, '2045-12-25', '2045-12-31'),
                                   (77799, '2045-12-18', '2045-12-24')]:
            self.env['edu.week'].create({'number': number, 'date_from': start, 'date_to': end})
        self.student_a.opening_balance = 500000
        recent = self.lesson(self.teacher_a, date='2045-12-26')
        recent.attendee_ids.present = False
        self.lesson(self.teacher_a, date='2045-12-19', state='cancel').attendee_ids.present = False
        self.lesson(self.teacher_a).attendee_ids.present = False
        alerts = self.env['edu.week.alert']
        with patch('odoo.fields.Datetime.now', return_value=datetime(2046, 1, 4, 12)):
            current = alerts._generate(self.week).filtered(lambda row: row.student_id == self.student_a)
            self.assertEqual((current.absent_streak, current.priority), (3, 'red_now'))
            self.lesson(self.teacher_a, date='2046-01-06', state='planned')
            alerts._generate(self.week)
            self.assertEqual((current.attendance_status, current.absent_streak, current.priority),
                             ('upcoming', 2, 'ok'))

    def test_empty_new_weeks_and_staff_views(self):
        self.assertEqual(self.week.overview['total'], 0)
        self.assertEqual(self.week.overview['teachers'], [])
        unsaved = self.env['edu.week'].new({'number': 77802, 'date_from': '2046-01-08', 'date_to': '2046-01-14'})
        self.assertEqual(unsaved.overview['total'], 0)
        self.lesson(self.teacher_a)
        staff = self.env['res.users'].with_context(no_reset_password=True).create({
            'name': 'Week Overview Staff', 'login': 'week-overview-staff',
            'groups_id': [fields.Command.set([self.env.ref('edu_gvnn.group_edu_staff').id])]})
        overview = self.week.with_user(staff).overview
        self.assertEqual(overview['total'], 1)
        self.assertNotIn('teacher_amount', overview)
        self.assertNotIn('teacher_rate', overview['teachers'][0])
        action = self.week.with_user(staff).action_view_sessions(self.teacher_a.id)
        self.assertEqual(self.env['edu.session'].with_user(staff).search_count(action['domain']), 1)
        arch = etree.fromstring(self.env['edu.week'].with_user(staff).get_view(
            view_id=self.env.ref('edu_gvnn.view_edu_week_form').id, view_type='form')['arch'])
        self.assertTrue(arch.xpath('//field[@name="overview"][@widget="edu_week_overview"]'))
        self.assertFalse(arch.xpath('//button[@name="action_lock"]'))
        self.assertEqual(self.env.ref('edu_gvnn.action_edu_week').view_mode, 'tree,form')

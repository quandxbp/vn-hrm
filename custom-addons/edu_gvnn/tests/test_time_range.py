from lxml import etree
from odoo.exceptions import UserError
from odoo.tests import Form, TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestSessionTimeRange(TransactionCase):
    def test_range_widget_loads_both_endpoints_on_form_and_lists(self):
        for xmlid, kind in [('view_edu_session_form','form'), ('view_edu_session_tree','tree'),
                            ('view_edu_session_video_tree','tree')]:
            view = self.env.ref('edu_gvnn.' + xmlid)
            arch = etree.fromstring(self.env['edu.session'].get_view(view_id=view.id,view_type=kind)['arch'])
            self.assertEqual(len(arch.xpath('//field[@name="time_start"][@widget="edu_session_time_range"]')),1)
            self.assertTrue(arch.xpath('//field[@name="time_end"]'))

    def test_changing_range_preserves_billing_and_locked_lessons(self):
        teacher = self.env['edu.teacher'].create({'name':'Time Range Teacher'})
        self.env['edu.teacher.rate'].create({'teacher_id':teacher.id,'date_from':'2052-01-01','rate':200000})
        student = self.env['edu.student'].create({'name_vi':'Time Range Student'})
        session = self.env['edu.session'].create({'date':'2052-01-02','teacher_id':teacher.id,
            'time_start':20.5,'time_end':21,'student_hours':1,'teacher_hours':.5,
            'attendee_ids':[(0,0,{'student_id':student.id})]})
        session.action_confirm_taught()
        # Editing the start must leave the selected endpoint alone, including midnight.
        session.time_end = 20.5
        with Form(session) as form:
            form.time_start = 20
        self.assertEqual((session.time_start, session.time_end, session.minutes), (20,20.5,30))
        session.time_end = 0
        with Form(session) as form:
            form.time_start = 21
            self.assertEqual(form.time_end,0)
        self.assertEqual(session.time_end,0)
        session.write({'time_start':23.5,'time_end':.25})
        self.assertEqual(session.minutes,45)
        self.assertEqual((session.student_hours,session.teacher_hours),(1,.5))
        self.assertEqual(session.teacher_amount,100000)
        self.assertEqual(session.attendee_ids.charge_amount,200000)
        period = self.env['edu.payroll.period'].create({'date_from':'2052-01-01'})
        period.action_lock()
        with self.assertRaises(UserError):
            session.write({'time_end':1})

from lxml import etree
from odoo import fields
from odoo.exceptions import AccessError
from odoo.tests import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestBillingVisibility(TransactionCase):
    def setUp(self):
        super().setUp()
        self.staff, self.manager = [self.env['res.users'].with_context(no_reset_password=True).create({
            'name': 'Billing visibility '+role, 'login': 'test-billing-visibility-'+role,
            'groups_id': [fields.Command.set([self.env.ref('base.group_user').id, self.env.ref(group).id])]})
            for role,group in [('staff','edu_gvnn.group_edu_staff'),('manager','edu_gvnn.group_edu_manager')]]
        teacher=self.env['edu.teacher'].create({'name':'Billing visibility teacher'})
        self.env['edu.teacher.rate'].create({'teacher_id':teacher.id,'date_from':'2053-01-01','rate':200000})
        student=self.env['edu.student'].create({'name_vi':'Billing visibility student'})
        self.session=self.env['edu.session'].create({'date':'2053-01-02','teacher_id':teacher.id,
            'student_hours':.5,'teacher_hours':.5,'state':'done','attendee_ids':[(0,0,{'student_id':student.id})]})

    def test_staff_can_read_numbers_but_not_converted_money(self):
        self.assertEqual(self.env.ref('edu_gvnn.module_category_edu_gvnn').name,'Giáo viên nước ngoài')
        values=self.session.with_user(self.staff).read(['student_hours','teacher_hours'])[0]
        self.assertEqual((values['student_hours'],values['teacher_hours']),(.5,.5))
        for name in ['student_amount','teacher_amount']:
            self.assertNotIn(name,self.env['edu.session'].with_user(self.staff).fields_get())
            with self.assertRaises(AccessError):
                self.session.with_user(self.staff).read([name])
        values=self.session.with_user(self.manager).read(['student_amount','teacher_amount'])[0]
        self.assertEqual((values['student_amount'],values['teacher_amount']),(100000,100000))
        self.session.with_user(self.staff).write({'student_hours':.75,'teacher_hours':1,'billing_adjustment_reason':'Office correction'})
        values=self.session.with_user(self.manager).read(['student_amount','teacher_amount'])[0]
        self.assertEqual((values['student_amount'],values['teacher_amount']),(150000,200000))

    def test_staff_and_manager_views_use_the_correct_widgets(self):
        for user,money in [(self.staff,False),(self.manager,True)]:
            model=self.env['edu.session'].with_user(user)
            tree=etree.fromstring(model.get_view(view_id=self.env.ref('edu_gvnn.view_edu_session_tree').id,view_type='tree')['arch'])
            for name in ['student_hours','teacher_hours']:
                nodes=tree.xpath('//field[@name="%s"]'%name)
                self.assertEqual(len(nodes),1)
                self.assertEqual(nodes[0].get('widget'), 'edu_billing_hours')
                self.assertEqual('amount_field' in nodes[0].get('options', ''), money)
            form=etree.fromstring(model.get_view(view_id=self.env.ref('edu_gvnn.view_edu_session_form').id,view_type='form')['arch'])
            for name in ['student_amount','teacher_amount','charge_amount']:
                self.assertEqual(bool(form.xpath('//field[@name="%s"]'%name)),money)

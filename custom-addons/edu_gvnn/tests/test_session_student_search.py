from lxml import etree

from odoo import fields
from odoo.tests import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestSessionStudentSearch(TransactionCase):
    def test_student_selection_includes_absence_and_combines_filters(self):
        students = self.env['edu.student'].create([
            {'name_vi': 'Search Student One', 'name_en': 'Lily'},
            {'name_vi': 'Search Student Two', 'name_en': 'Lily'},
        ])
        teacher = self.env['edu.teacher'].create({'name': 'Student Search Teacher'})
        sessions = self.env['edu.session'].create([
            {'teacher_id': teacher.id, 'date': '2036-01-01', 'state': state,
             'attendee_ids': [fields.Command.create({
                 'student_id': student.id, 'present': present})]}
            for student, present, state in [
                (students[0], False, 'done'), (students[1], True, 'cancel')]
        ])
        view = self.env.ref('edu_gvnn.view_edu_session_search')
        node = etree.fromstring(view.arch_db).find(".//field[@name='student_ids']")
        self.assertIsNotNone(node)
        self.assertIsNone(node.get('filter_domain'), 'Text input must use the default ilike search')
        scope = [('id', 'in', sessions.ids)]

        def selected(ids, extra=None):
            domain = [('student_ids', 'in', ids)]
            return self.env['edu.session'].search(scope + domain + (extra or []))

        self.assertEqual(selected([students[0].id]), sessions[0])
        self.assertEqual(selected([students[1].id]), sessions[1])
        self.assertEqual(set(selected(students.ids).ids), set(sessions.ids))
        self.assertEqual(selected(students.ids, [('state', '=', 'done')]), sessions[0])
        self.assertEqual(sessions[0].student_ids, students[0])
        self.assertEqual(set(self.env['edu.session'].search(
            scope + [('student_ids', 'ilike', 'lily')]).ids), set(sessions.ids))
        self.assertEqual(self.env['edu.session'].search(
            scope + [('student_ids', 'ilike', 'Search Student One')]), sessions[0])
        self.assertEqual(self.env['edu.session'].search(
            scope + [('student_ids', 'in', students[0].ids)]), sessions[0])
        students[0].active = False
        self.assertTrue(self.env['edu.student'].with_context(active_test=False).name_search('Lily'))
        self.assertEqual(selected(students[0].ids), sessions[0])
        for xmlid in ('action_edu_session', 'action_edu_session_video'):
            self.assertEqual(self.env.ref('edu_gvnn.' + xmlid).search_view_id, view)

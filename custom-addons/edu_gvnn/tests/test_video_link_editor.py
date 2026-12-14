from odoo import fields
from odoo.exceptions import UserError, ValidationError
from odoo.tests import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestVideoLinkEditor(TransactionCase):
    def setUp(self):
        super().setUp()
        teacher = self.env['edu.teacher'].create({'name': 'Video Editor Teacher'})
        self.session = self.env['edu.session'].create({
            'date': '2054-02-03', 'teacher_id': teacher.id,
            'google_drive_url': 'https://drive.google.com/file/d/editor_first_12345/view'})
        self.part = self.env['edu.session.recording.part'].create({
            'session_id': self.session.id, 'number': 2,
            'google_drive_url': 'https://drive.google.com/file/d/editor_second_12345/view'})
        self.spec = {'google_drive_url': {}, 'youtube_url': {}, 'recording_part_ids': {
            'fields': {'number': {}, 'google_drive_url': {}, 'youtube_url': {}}}}

    def test_web_save_updates_primary_and_parts_together(self):
        values = {'google_drive_url': 'https://drive.google.com/file/d/editor_newfirst_12345/view',
                  'recording_part_ids': [
                      fields.Command.update(self.part.id, {'google_drive_url': 'https://docs.google.com/file/d/editor_newsecond_12345/view'}),
                      fields.Command.create({'number': 3, 'google_drive_url': 'https://drive.google.com/file/d/editor_third_12345/view'})]}
        self.session.web_save(values, specification=self.spec)
        self.assertEqual(self.session.google_drive_url, values['google_drive_url'])
        self.assertEqual(self.part.google_drive_url, values['recording_part_ids'][0][2]['google_drive_url'])
        self.assertEqual(self.session.recording_part_ids.mapped('number'), [2, 3])

    def test_youtube_web_save_does_not_change_drive(self):
        before = (self.session.google_drive_url, self.part.google_drive_url)
        self.session.web_save({'youtube_url': 'https://youtu.be/editor_first', 'recording_part_ids': [
            fields.Command.update(self.part.id, {'youtube_url': 'https://youtu.be/editor_second'})]}, specification=self.spec)
        self.assertEqual((self.session.google_drive_url, self.part.google_drive_url), before)
        self.assertEqual(self.part.youtube_url, 'https://youtu.be/editor_second')

    def test_invalid_part_rolls_back_whole_web_save(self):
        before = (self.session.google_drive_url, self.part.google_drive_url)
        with self.assertRaises(ValidationError), self.env.cr.savepoint():
            self.session.web_save({'google_drive_url': 'https://drive.google.com/file/d/editor_newfirst_12345/view',
                'recording_part_ids': [fields.Command.update(self.part.id, {'google_drive_url': 'https://example.com/invalid'})]}, specification=self.spec)
        self.assertEqual((self.session.google_drive_url, self.part.google_drive_url), before)

    def test_locked_session_rejects_web_save(self):
        self.session.with_context(edu_payroll_internal=True).write({'paid': True})
        with self.assertRaises(UserError), self.env.cr.savepoint():
            self.session.web_save({'youtube_url': 'https://youtu.be/editor_locked'}, specification=self.spec)
        self.assertFalse(self.session.youtube_url)

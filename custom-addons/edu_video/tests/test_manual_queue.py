import importlib.util
from pathlib import Path
from unittest.mock import patch

from odoo import fields
from odoo.exceptions import UserError
from odoo.tests import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestManualVideoQueue(TransactionCase):
    def setUp(self):
        super().setUp()
        self.config=self.env.ref('edu_video.config_default').sudo()
        self.config.write({'auto_upload':True,'processing_enabled':False})
        self.teacher=self.env['edu.teacher'].create({'name':'Manual queue teacher','teaching_title':'mr'})
        self.student=self.env['edu.student'].create({'name_vi':'Manual queue student','name_en':'Alex'})
        self.counter=0

    def lesson(self, **values):
        self.counter+=1
        return self.env['edu.session'].create({'teacher_id':self.teacher.id,'date':'2038-01-04',
            'google_drive_url':'https://drive.google.com/file/d/manual_queue_file_%04d/view'%self.counter,
            'attendee_ids':[fields.Command.create({'student_id':self.student.id})],**values})

    def test_saving_main_and_extra_drive_links_never_queues(self):
        session=self.lesson()
        session.google_drive_url='https://drive.google.com/file/d/manual_queue_changed_12345/view'
        part=self.env['edu.session.recording.part'].create({'session_id':session.id,'number':2,
            'google_drive_url':'https://drive.google.com/file/d/manual_queue_part_12345/view'})
        part.google_drive_url='https://drive.google.com/file/d/manual_queue_part_changed_12345/view'
        self.assertFalse(session.video_job_ids)

    @patch('odoo.addons.edu_video.models.job.requests.request')
    def test_bulk_is_idempotent_skips_history_and_continues_after_bad_link(self, request):
        fresh=self.lesson()
        self.env['edu.session.recording.part'].create({'session_id':fresh.id,'number':2,
            'google_drive_url':'https://drive.google.com/file/d/manual_bulk_second_12345/view'})
        uploaded=self.lesson(youtube_url='https://youtu.be/existingvideo')
        cancelled=self.lesson(state='cancel')
        invalid=self.lesson(google_drive_url='https://example.com/not-a-drive-video')
        queued=self.lesson()
        queued._enqueue_video()
        failed=self.lesson()
        old_failed=failed._enqueue_video()
        old_failed.write({'state':'failed','upload_url':'https://example.com/private-old-session'})
        uncertain=self.lesson()
        old_uncertain=uncertain._enqueue_video()
        old_uncertain.write({'state':'uncertain'})
        done=self.lesson()
        old_done=done._enqueue_video()
        old_done.write({'state':'done','video_url':'https://youtu.be/deletedvideo'})
        selection=fresh|uploaded|cancelled|invalid|queued|failed|uncertain|done
        before=self.env['edu.video.job'].search_count([])
        result=selection.action_upload_youtube_bulk()
        self.assertEqual(self.env['edu.video.job'].search_count([]),before+2)
        self.assertEqual(len(fresh.video_job_ids),2)
        self.assertFalse(uploaded.video_job_ids or cancelled.video_job_ids or invalid.video_job_ids)
        self.assertEqual(old_failed.state,'failed')
        self.assertEqual(old_uncertain.state,'uncertain')
        self.assertEqual(old_done.state,'done')
        self.assertEqual(result['params']['type'],'warning')
        selection.action_upload_youtube_bulk()
        self.assertEqual(self.env['edu.video.job'].search_count([]),before+2)
        request.assert_not_called()

    def test_selection_takes_priority_over_domain_and_empty_selection_uses_domain(self):
        selected=self.lesson()
        filtered=self.lesson()
        selected.with_context(active_domain=[('id','=',filtered.id)]).action_upload_youtube_bulk()
        self.assertTrue(selected.video_job_ids)
        self.assertFalse(filtered.video_job_ids)
        self.env['edu.session'].with_context(active_domain=[('id','=',filtered.id)]).action_upload_youtube_bulk()
        self.assertTrue(filtered.video_job_ids)
        with self.assertRaises(UserError):
            self.env['edu.session'].action_upload_youtube_bulk()

    def test_uploaded_first_part_does_not_block_missing_second_part(self):
        session=self.lesson(youtube_url='https://youtu.be/firstuploaded')
        part=self.env['edu.session.recording.part'].create({'session_id':session.id,'number':2,
            'google_drive_url':'https://drive.google.com/file/d/manual_only_second_12345/view'})
        session.action_upload_youtube_bulk()
        self.assertEqual(len(session.video_job_ids),1)
        self.assertEqual(session.video_job_ids.recording_part_id,part)
        self.assertEqual(session.youtube_url,'https://youtu.be/firstuploaded')

    def test_nonmanager_cannot_start_bulk(self):
        with self.assertRaises(UserError):
            self.lesson().with_user(self.env.ref('base.public_user')).action_upload_youtube_bulk()

    @patch('odoo.addons.edu_video.models.job.requests.request')
    def test_week_lock_preserves_queued_jobs_and_blocks_active_upload(self, request):
        week = self.env['edu.week'].create({'number': 87001,
            'date_from': '2038-01-04', 'date_to': '2038-01-10'})
        session = self.lesson()
        job = session._enqueue_video()
        job.state = 'downloading'
        with self.assertRaises(UserError), self.env.cr.savepoint():
            week.action_lock()
        self.assertFalse(week.is_locked)
        job.state = 'queued'
        week.action_lock()
        with patch.object(type(self.config), '_ready'):
            self.config.processing_enabled = True
            self.env['edu.video.job']._cron_process()
        self.assertEqual(job.state, 'queued')
        self.assertFalse(job.upload_url)
        with self.assertRaises(UserError):
            session._enqueue_video()
        with self.assertRaises(UserError):
            job._guard()
        request.assert_not_called()
        week.action_unlock()
        self.assertEqual(session._enqueue_video(), job)

    def test_upgrade_disables_legacy_auto_flag_without_touching_queue(self):
        session=self.lesson()
        job=session._enqueue_video()
        path=Path(__file__).resolve().parents[1]/'migrations/17.0.1.10.0/post-migration.py'
        spec=importlib.util.spec_from_file_location('manual_queue_migration',path)
        migration=importlib.util.module_from_spec(spec)
        spec.loader.exec_module(migration)
        migration.migrate(self.env.cr,'17.0.1.9.0')
        self.config.invalidate_recordset()
        self.assertFalse(self.config.auto_upload)
        self.assertEqual(job.state,'queued')
        self.assertEqual(session.video_job_ids,job)

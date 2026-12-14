from datetime import datetime, timedelta
from unittest.mock import patch

from odoo import fields
from odoo.tests import TransactionCase, tagged

from ..models.review import ReviewError, ReviewWait
from ..models.retry_policy import next_window, retry_seconds, daily_quota


@tagged('post_install','-at_install')
class TestNightRecovery(TransactionCase):
    def setUp(self):
        super().setUp()
        self.now = datetime(2026,11,14,18)  # 01:00 on 15/11 in Vietnam
        self.config = self.env.ref('edu_video.config_default').sudo()
        self.config.write({'review_enabled':True,'review_execution':'sync','review_api_key':'fake',
                           'drive_state':'connected','refresh_token':'fake-drive',
                           'review_cooldown_until':False,'review_next_inference_at':False,
                           'review_off_peak_only':False,
                           'review_night_enabled':True,'review_night_max_reports':5,'review_night_max_nights':3})
        self.env['ir.config_parameter'].sudo().set_param('database.is_neutralized','False')
        self.teacher = self.env['edu.teacher'].create({'name':'Night Recovery Teacher'})
        self.session = self.env['edu.session'].create({'date':'2056-01-03','teacher_id':self.teacher.id,
            'time_start':20,'time_end':20.5,'google_drive_url':'https://drive.google.com/file/d/night_source_12345/view'})
        self.owned_reviews = self.env['edu.session.review']
        self.review = self.make_review(self.session)
        original_search = self.env['edu.session.review'].search
        def own_search(records, domain, *args, **kwargs):
            return original_search([('id', 'in', self.owned_reviews.ids)] + domain, *args, **kwargs)
        scoped = patch.object(type(self.review), 'search', own_search)
        scoped.start(); self.addCleanup(scoped.stop)
        candidates = patch.object(type(self.review),'_night_recovery_candidates',
            lambda model:self.owned_reviews.filtered(lambda r:r.state=='failed').sorted('id'))
        candidates.start(); self.addCleanup(candidates.stop)
        for target,name,kwargs in [(type(self.review),'_checkpoint',{}),
            ('odoo.addons.edu_session_review.models.review.requests','request',{'side_effect':AssertionError('No network')})]:
            mocked = patch.object(target,name,**kwargs) if not isinstance(target,str) else patch(target+'.'+name,**kwargs)
            mocked.start(); self.addCleanup(mocked.stop)

    def make_review(self, session):
        review = self.env['edu.session.review'].create({'session_id':session.id,'model_name':'test',
            'state':'failed','execution_mode':'sync','source_signature':session._review_signature(),
            'prompt_version':'2.1','planned_minutes':30,'roster_snapshot':[],
            'last_error_type':'HTTP_503','last_error_stage':'inference','attempts':4,
            'error':'Gemini HTTP 503','part_ids':[fields.Command.create({'number':1,
                'source_url':session.google_drive_url,'file_id':'night_source_12345','state':'ready',
                'total_bytes':128,'uploaded_bytes':128,'gemini_name':'files/night_test',
                'gemini_uri':'https://generativelanguage.googleapis.com/v1beta/files/night_test'})]})
        self.env.cr.execute('UPDATE edu_session_review SET create_date=%s WHERE id=%s',[self.now-timedelta(hours=1),review.id])
        review.invalidate_recordset(['create_date'])
        self.owned_reviews |= review
        return review

    def test_window_boundaries_vietnam_and_cross_midnight(self):
        for utc,inside in [(datetime(2026,11,14,17,29),False),(datetime(2026,11,14,17,30),True),
                           (datetime(2026,11,14,22,29),True),(datetime(2026,11,14,22,30),False)]:
            self.assertEqual(next_window(utc)[2],inside)
        self.assertEqual(next_window(datetime(2026,11,14,10),23,5)[0],datetime(2026,11,14,16))
        self.assertEqual(next_window(self.now,after_today=True)[0],datetime(2026,11,15,17,30))

    def test_retry_after_and_quota_metadata(self):
        self.assertEqual(retry_seconds({'Retry-After':'120'},{},self.now),120)
        self.assertEqual(retry_seconds({'Retry-After':'NaN'},{},self.now),0)
        self.assertEqual(retry_seconds({}, {'details':[{'@type':'type.googleapis.com/google.rpc.RetryInfo','retryDelay':'300s'}]},self.now),300)
        self.assertTrue(daily_quota({'details':[{'violations':[{'quotaId':'GenerateRequestsPerDay'}]}]}))
        self.assertFalse(daily_quota({'details':[{'violations':[{'quotaId':'GenerateRequestsPerMinute'}]}]}))
        self.assertEqual(retry_seconds({}, {'details':None}, self.now),0)
        self.assertFalse(daily_quota({'details':[{'violations':[None]}]}))

    def test_cooldown_respects_retry_after_and_daily_reset(self):
        self.review.retry_after_seconds=3600
        with patch.object(fields.Datetime,'now',return_value=self.now):
            retry,due=self.review._retry_schedule(ReviewError('503',True,http_status=503),1,True)
            self.assertTrue(retry); self.assertGreaterEqual(due,self.now+timedelta(hours=1))
            self.assertFalse(self.config.review_cooldown_until)
            self.review.write({'last_error_type':'HTTP_429','daily_quota_exhausted':True,'retry_after_seconds':0})
            _,due=self.review._retry_schedule(ReviewError('429',True,http_status=429),1,True)
            self.assertGreaterEqual(due,datetime(2026,11,15,8))

    def test_503_delays_only_the_failed_report(self):
        with patch.object(fields.Datetime, 'now', return_value=self.now):
            retry, due = self.review._retry_schedule(ReviewError('503', True, http_status=503), 3, True)
        self.assertTrue(retry)
        self.assertEqual(due, self.now + timedelta(hours=2))
        self.assertFalse(self.config.review_cooldown_until)

    def test_off_peak_daytime_ready_report_waits_without_sending(self):
        self.config.review_off_peak_only = True
        self.review.write({'state': 'analyzing', 'attempts': 3})
        with patch.object(fields.Datetime, 'now', return_value=datetime(2026,11,14,10)):
            self.assertFalse(self.review._step())
        self.assertEqual(self.review.next_attempt, datetime(2026,11,14,17,30))
        self.assertEqual(self.review.attempts, 3)
        self.assertTrue(self.review.wait_reason)
        self.assertFalse(self.review.analysis_started)

    def test_off_peak_window_checked_immediately_before_api_send(self):
        self.config.review_off_peak_only = True
        for now in [datetime(2026,11,14,17,29,59), datetime(2026,11,14,22,30)]:
            with self.subTest(now=now), patch.object(fields.Datetime, 'now', return_value=now):
                with self.assertRaises(ReviewWait):
                    self.review._gemini('POST', '/v1beta/models/test:generateContent', json={})
        self.assertFalse(self.config.review_next_inference_at)

    def test_off_peak_ready_report_inside_window_reaches_inference(self):
        self.config.review_off_peak_only = True
        self.review.state = 'analyzing'
        with patch.object(fields.Datetime, 'now', return_value=self.now), \
             patch.object(type(self.review), '_gemini', side_effect=ReviewError('503', True, http_status=503)) as send:
            with self.assertRaises(ReviewError):
                self.review._step()
            send.assert_called_once()
        self.assertFalse(self.review.analysis_started)

    def test_window_boundary_yield_preserves_worker_attempts(self):
        self.config.review_off_peak_only = True
        self.review.write({'state': 'analyzing', 'attempts': 3, 'next_attempt': False})
        due = self.now + timedelta(days=1)
        with patch.object(fields.Datetime, 'now', return_value=self.now), \
             patch.object(type(self.review), '_step', side_effect=ReviewWait(due)):
            self.review._cron_process()
        self.assertEqual(self.review.attempts, 3)
        self.assertEqual(self.review.next_attempt, due)
        self.assertFalse(self.review.analysis_started)

    def test_off_peak_retry_after_window_end_is_deferred_to_next_night(self):
        self.config.review_off_peak_only = True
        with patch.object(fields.Datetime, 'now', return_value=datetime(2026,11,14,22,20)):
            retry, due = self.review._retry_schedule(ReviewError('503', True, http_status=503), 1, True)
        self.assertTrue(retry)
        self.assertEqual(due, datetime(2026,11,15,17,30))

    def test_off_peak_manual_queue_has_finite_three_day_lifetime(self):
        self.config.review_off_peak_only = True
        self.review.write({'state': 'queued', 'manual_retry_at': self.now-timedelta(days=2)})
        with patch.object(fields.Datetime, 'now', return_value=self.now):
            self.assertFalse(self.review._expired())
            self.review.manual_retry_at = self.now-timedelta(days=4)
            self.assertTrue(self.review._expired())

    def test_off_peak_expired_provider_file_is_refreshed_without_inference(self):
        self.config.review_off_peak_only = True
        self.review.write({'state': 'analyzing', 'manual_retry_at': self.now-timedelta(days=1)})
        self.review.part_ids.gemini_name = 'files/night-test'
        with patch.object(fields.Datetime, 'now', return_value=self.now), \
             patch.object(type(self.review), '_gemini', side_effect=ReviewError('missing file', http_status=404)) as call:
            self.assertTrue(self.review._step())
            self.assertEqual(call.call_args.args[0], 'GET')
        self.assertEqual(self.review.part_ids.state, 'download')
        self.assertFalse(self.review.part_ids.gemini_name)
        self.assertFalse(self.review.analysis_started)

    def test_quota_wait_allows_drive_preparation_but_blocks_gemini_upload(self):
        self.config.review_cooldown_until = self.now + timedelta(hours=1)
        self.review.write({'state': 'queued', 'next_attempt': False})
        self.review.part_ids.write({'state': 'download', 'total_bytes': 0})
        with patch.object(fields.Datetime, 'now', return_value=self.now), \
             patch.object(type(self.review.part_ids), '_metadata') as metadata:
            self.assertTrue(self.review._step())
            metadata.assert_called_once()
        self.review.part_ids.write({'state': 'upload', 'total_bytes': 128})
        with patch.object(fields.Datetime, 'now', return_value=self.now):
            self.assertFalse(self.review._step())
        self.assertEqual(self.review.next_attempt, self.config.review_cooldown_until)
        self.assertTrue(self.review.wait_reason)
        self.assertFalse(self.review.analysis_started)

    def test_pacing_yield_does_not_reset_failed_attempts_or_response_intent(self):
        self.review.write({'state': 'analyzing', 'attempts': 3, 'next_attempt': False})
        self.config.review_next_inference_at = self.now + timedelta(minutes=2)
        with patch.object(fields.Datetime, 'now', return_value=self.now):
            self.review._cron_process()
        self.assertEqual(self.review.attempts, 3)
        self.assertEqual(self.review.error, 'Gemini HTTP 503')
        self.assertTrue(self.review.wait_reason)
        self.assertFalse(self.review.analysis_started)
        self.assertEqual(self.review.next_attempt, self.config.review_next_inference_at)

    def test_inference_reserves_two_minute_spacing_before_network(self):
        import requests
        response = requests.Response()
        response.status_code = 200
        response._content = b'{}'
        response._content_consumed = True
        with patch.object(fields.Datetime, 'now', return_value=self.now), \
             patch('odoo.addons.edu_session_review.models.review.requests.request', return_value=response) as send:
            with self.review._gemini('POST', '/v1beta/models/test:generateContent', json={}):
                pass
            send.assert_called_once()
        self.assertEqual(self.config.review_next_inference_at, self.now + timedelta(minutes=2))

    def test_quota_wait_does_not_delete_provider_files(self):
        self.review.state = 'done'
        self.config.review_cooldown_until = self.now + timedelta(hours=1)
        with patch.object(fields.Datetime, 'now', return_value=self.now):
            self.review._cleanup()
        self.assertTrue(self.review.cleanup_pending)
        self.assertEqual(self.review.part_ids.gemini_name, 'files/night_test')

    def test_daytime_only_plans_and_night_resumes_same_record_once(self):
        before=self.env['edu.session.review'].search_count([])
        self.review._plan_and_admit_night(datetime(2026,11,14,10))
        self.assertEqual(self.review.state,'failed'); self.assertEqual(self.review.attempts,4)
        self.assertEqual(self.review.night_status,'waiting')
        self.review._plan_and_admit_night(self.now)
        self.assertEqual(self.review.state,'queued'); self.assertEqual(self.review.night_recovery_count,1)
        self.assertFalse(self.review.analysis_started)
        self.assertEqual(self.review.night_history[0]['attempts'],4)
        self.assertEqual(self.review.part_ids.gemini_name,'files/night_test')
        self.review.state='failed'
        self.review._plan_and_admit_night(self.now+timedelta(minutes=30))
        self.assertEqual(self.review.state,'failed'); self.assertEqual(self.review.night_recovery_count,1)
        self.assertEqual(self.env['edu.session.review'].search_count([]),before)

    def test_budget_and_maximum_nights(self):
        self.config.review_night_max_reports=1
        other=self.env['edu.session'].create({'date':'2056-01-04','teacher_id':self.teacher.id,
            'time_start':20,'time_end':20.5,'google_drive_url':self.session.google_drive_url})
        second=self.make_review(other)
        self.review._plan_and_admit_night(self.now)
        self.assertEqual(second.state,'failed'); self.assertGreater(second.night_next_at,self.now)
        self.review.write({'state':'failed','night_recovery_count':3})
        self.review._plan_and_admit_night(self.now+timedelta(days=1))
        self.assertEqual(self.review.night_status,'limit')

    def test_uncertain_saved_results_and_newer_reports_are_never_resent(self):
        self.review.analysis_started=True
        self.review._plan_and_admit_night(self.now)
        self.assertEqual(self.review.state,'failed'); self.assertEqual(self.review.night_status,'manual')
        self.assertTrue(self.review.analysis_started)
        self.review.write({'analysis_started':False,'result_json':{'saved':True}})
        self.assertFalse(self.review._safe_night_candidate())
        self.review.result_json=False
        newer=self.make_review(self.session)
        self.assertFalse(self.review._safe_night_candidate())
        self.assertTrue(newer._safe_night_candidate())

    def test_permission_errors_and_locked_weeks_are_manual(self):
        self.review.write({'last_error_type':'HTTP_403','last_error_stage':'drive_metadata'})
        self.assertFalse(self.review._safe_night_candidate())
        self.review.write({'last_error_type':'HTTP_503','last_error_stage':'inference'})
        week=self.env['edu.week'].create({'number':99731,'date_from':'2056-01-01','date_to':'2056-01-07'})
        self.session.week_id=week; week.action_lock()
        self.assertFalse(self.review._safe_night_candidate())

    def test_old_files_are_refreshed_but_partial_uploads_resume(self):
        part=self.review.part_ids
        part.write({'state':'upload','gemini_name':False,'gemini_uri':False,'upload_url':'https://generativelanguage.googleapis.com/upload/session','uploaded_bytes':64})
        self.review._plan_and_admit_night(self.now)
        self.assertEqual(part.uploaded_bytes,64); self.assertTrue(part.upload_url)
        self.review.write({'state':'failed','night_recovery_date':False})
        self.env.cr.execute('UPDATE edu_session_review SET create_date=%s WHERE id=%s',[self.now-timedelta(days=3),self.review.id])
        self.review.invalidate_recordset(['create_date'])
        self.review._plan_and_admit_night(self.now)
        self.assertEqual(part.state,'download'); self.assertFalse(part.upload_url)
        self.assertTrue(self.review.night_history)

    def test_two_calls_limit_and_pause_outside_window(self):
        self.review.write({'night_recovery_active':True,'night_recovery_started':self.now,'night_inference_calls':2})
        with patch.object(fields.Datetime,'now',return_value=self.now):
            retry,_=self.review._retry_schedule(ReviewError('503',True,http_status=503),1,True)
            self.assertFalse(retry)
        self.review.state='queued'
        with patch.object(fields.Datetime,'now',return_value=datetime(2026,11,14,23)):
            self.assertFalse(self.review._step())
        self.assertEqual(self.review.state,'failed'); self.assertTrue(self.review.night_next_at)

    def test_expiry_uses_recovery_start_and_cleanup_preserves_retry_sources(self):
        self.env.cr.execute('UPDATE edu_session_review SET create_date=%s WHERE id=%s',[self.now-timedelta(days=3),self.review.id])
        self.review.invalidate_recordset(['create_date'])
        self.review.write({'night_recovery_active':True,'night_recovery_started':self.now})
        with patch.object(fields.Datetime,'now',return_value=self.now):
            self.assertFalse(self.review._expired())
            self.review._cleanup()
        self.assertEqual(self.review.part_ids.gemini_name,'files/night_test')

    def test_legacy_drive_error_only_admits_metadata_preflight(self):
        self.review.write({'last_error_type':'UserError','last_error_stage':'drive_metadata'})
        self.assertFalse(self.review._safe_night_candidate())  # old uploads cannot be assumed safe
        self.review.part_ids.write({'state':'download','total_bytes':0,'uploaded_bytes':0,'gemini_name':False,'gemini_uri':False})
        self.assertTrue(self.review._safe_night_candidate())
        self.review._plan_and_admit_night(self.now)
        self.assertEqual(self.review.state,'queued')
        with patch.object(fields.Datetime,'now',return_value=self.now), \
             patch.object(type(self.review.part_ids),'_metadata') as metadata:
            self.assertTrue(self.review._step())
            metadata.assert_called_once()
        self.assertFalse(self.review.analysis_started)

    def test_worker_is_disabled_on_neutralized_db_and_during_cooldown(self):
        with patch.object(type(self.review),'_step') as step:
            self.env['ir.config_parameter'].sudo().set_param('database.is_neutralized','True')
            self.review._cron_process()
            step.assert_not_called()
            self.env['ir.config_parameter'].sudo().set_param('database.is_neutralized','False')
            self.config.review_cooldown_until=self.now+timedelta(hours=1)
            with patch.object(fields.Datetime,'now',return_value=self.now):
                self.review._cron_process()
            step.assert_not_called()
        self.assertEqual(self.review.night_recovery_count,0)

    def test_worker_admission_and_completion_share_the_sequential_lock(self):
        model=self.env['edu.session.review']
        original_search=model.search
        def scoped_search(records,domain,*args,**kwargs):
            return original_search([('id','in',self.owned_reviews.ids)]+domain,*args,**kwargs)
        calls=[]
        def complete(review):
            calls.append(review.id)
            review.state='done'
            return True
        with patch.object(type(self.review),'search',scoped_search), \
             patch.object(type(self.review),'_step',complete), \
             patch.object(fields.Datetime,'now',return_value=self.now):
            self.review._cron_process()
        self.assertEqual(calls,[self.review.id])
        self.assertEqual(self.review.night_status,'done')
        self.assertFalse(self.review.night_recovery_active)

    def test_cleanup_does_not_expire_a_fresh_recovery_of_an_old_report(self):
        self.env.cr.execute('UPDATE edu_session_review SET create_date=%s WHERE id=%s',[self.now-timedelta(days=3),self.review.id])
        self.review.invalidate_recordset(['create_date'])
        self.review.write({'state':'queued','night_recovery_active':True,'night_recovery_started':self.now})
        original_search=self.env['edu.session.review'].search
        def scoped_search(records,domain,*args,**kwargs):
            return original_search([('id','in',self.owned_reviews.ids)]+domain,*args,**kwargs)
        with patch.object(type(self.review),'search',scoped_search), \
             patch.object(type(self.review),'_cleanup') as cleanup, \
             patch.object(fields.Datetime,'now',return_value=self.now):
            self.review._cron_cleanup()
            cleanup.assert_not_called()
        self.assertEqual(self.review.state,'queued')

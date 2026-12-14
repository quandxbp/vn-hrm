import json
from lxml import html
from odoo.tests import TransactionCase, HttpCase, tagged


def fixtures(env):
    env.ref('edu_video.config_default').sudo().write({'auto_upload': False, 'processing_enabled': False, 'review_auto': False})
    week=env['edu.week'].create({'number': 99884, 'date_from': '2052-01-01', 'date_to': '2052-01-07'})
    teacher=env['edu.teacher'].create({'name': 'Review Portal Teacher'})
    other=env['edu.teacher'].create({'name': 'Other Review Teacher'})
    session=env['edu.session'].create({'date':'2052-01-02','teacher_id':teacher.id,
        'google_drive_url':'https://drive.google.com/file/d/portal_review_source/view',
        'youtube_url':'https://youtu.be/aBcDeFgH123'})
    review=env['edu.session.review'].create({'session_id':session.id,'model_name':'test-only',
        'prompt_version':'2.0',
        'state':'done','source_signature':session._review_signature(),
        'summary':'PRIVATE_REVIEW_SENTINEL <img src=x onerror=alert(1)>',
        'lesson_content':'CONTENT_SENTINEL','strengths':'STRENGTHS_SENTINEL','improvements':'IMPROVEMENTS_SENTINEL',
        'score_available':True,'score_total':7.5,'score_content':2,'score_instruction':2,
        'score_interaction':1.5,'score_management':2,'score_details':'SCORING_SENTINEL',
        'sufficient_data':True,'total_minutes':30,'teaching_minutes':25,'teaching_percent':83.3,
        'teaching_started_at':'Part 1 01:30','timing_note':'TIMING_SENTINEL',
        'timing_details':'SEGMENTS_SENTINEL','interaction_comment':'INTERACTION_SENTINEL',
        'quality_note':'QUALITY_SENTINEL','student_report':'STUDENT_ALERT_SENTINEL',
        'student_report_available':True,'student_alert_count':1})
    return week,teacher,other,session,review


@tagged('post_install','-at_install')
class TestPrivateTeacherReview(TransactionCase):
    def setUp(self):
        super().setUp()
        self.week,self.teacher,self.other,self.session,self.review=fixtures(self.env)
        self.page=self.env['edu.public.schedule'].with_user(self.env.ref('base.public_user'))

    def test_owner_receives_complete_allowlisted_report(self):
        translations = self.env['edu.session.review.english'].sudo()
        translations._store(self.review, translations._signature(self.review),
                            ['A clear lesson.', 'The teacher gave examples.'])
        status,data=self.page._teacher_session_review(self.teacher.schedule_edit_token,self.session.id)
        self.assertEqual(status,200)
        report=data['report']
        self.assertEqual(report['score_total'],7.5)
        self.assertEqual(report['time_display'], '25:00 / 30:00')
        self.assertEqual(report['ratio_display'], '83.3% of video duration')
        self.assertEqual(report['summary'], 'A clear lesson.')
        self.assertEqual(report['score_details'], 'The teacher gave examples.')
        for key in ('lesson_content','strengths','improvements','timing_note','timing_details','interaction_comment','quality_note','student_report'):
            self.assertNotIn(key, report)
        self.assertEqual(len(report['scores']),4)
        self.assertFalse(data['stale'])
        for field in ('result_json','error','requested_by','review_api_key','gemini_uri','source_signature'):
            self.assertNotIn(field,report)

    def test_teacher_translation_does_not_expose_original_or_stale_text(self):
        translations = self.env['edu.session.review.english'].sudo()
        old = translations._signature(self.review)
        translations._store(self.review, old, ['Old text.', 'Old evidence.'])
        self.review.write({'summary': 'Nhận xét mới', 'teaching_started_at': 'Phần 2 · 00:15'})
        translations._store(self.review, old, ['Outdated.', 'Old evidence.'])
        _, data = self.page._teacher_session_review(self.teacher.schedule_edit_token, self.session.id)
        self.assertIn('being prepared', data['report']['summary'])
        self.assertFalse(data['report']['score_details'])
        self.assertEqual(data['report']['teaching_started_at'], 'Part 2 · 00:15')
        self.assertEqual(self.review.summary, 'Nhận xét mới')

    def test_invalid_foreign_rotated_and_inactive_tokens_cannot_read(self):
        for token,sid,expected in [('',self.session.id,403),(self.other.schedule_edit_token,self.session.id,404),
                                   (self.teacher.schedule_edit_token,-1,404),(self.teacher.schedule_edit_token,True,404)]:
            status,data=self.page._teacher_session_review(token,sid)
            self.assertEqual(status,expected)
            self.assertNotIn('PRIVATE_REVIEW_SENTINEL',json.dumps(data))
        old=self.teacher.schedule_edit_token
        self.teacher.sudo().write({'schedule_edit_token':'x'*43})
        self.assertEqual(self.page._teacher_session_review(old,self.session.id)[0],403)
        self.teacher.active=False
        self.assertEqual(self.page._teacher_session_review('x'*43,self.session.id)[0],403)

    def test_latest_pending_and_failed_reviews_keep_completed_result_visible(self):
        latest=self.review.copy({'state':'analyzing','error':'INTERNAL_SECRET_SENTINEL'})
        status,data=self.page._teacher_session_review(self.teacher.schedule_edit_token,self.session.id)
        self.assertEqual(data['state'],'done')
        self.assertEqual(data['report']['score_total'],7.5)
        latest.state='failed'
        self.assertNotIn('INTERNAL_SECRET_SENTINEL',json.dumps(self.page._teacher_session_review(self.teacher.schedule_edit_token,self.session.id)))

    def test_public_projection_contains_no_review_content(self):
        public=self.page._get_values(self.teacher.name,str(self.week.number))
        self.assertFalse(public['review_enabled'])
        self.assertNotIn('review_metrics', public['rows'][0])
        self.assertNotIn('PRIVATE_REVIEW_SENTINEL',str(public))
        self.assertNotIn('STUDENT_ALERT_SENTINEL',str(public))
        editor=self.page._get_values(self.teacher.name,str(self.week.number),editor=self.teacher)
        self.assertTrue(editor['review_enabled'])
        self.assertNotIn('PRIVATE_REVIEW_SENTINEL',str(editor))
        metrics = editor['rows'][0]['review_metrics']
        self.assertEqual(metrics, self.session.ai_review_list_metrics)
        self.assertEqual(metrics['score_severity'], 'warning')

    def test_stale_report_is_explicitly_marked(self):
        self.session.google_drive_url='https://drive.google.com/file/d/portal_review_changed/view'
        status,data=self.page._teacher_session_review(self.teacher.schedule_edit_token,self.session.id)
        self.assertEqual(status,200)
        self.assertTrue(data['stale'])
        editor = self.page._get_values(self.teacher.name, str(self.week.number), editor=self.teacher)
        self.assertFalse(editor['rows'][0]['review_metrics'])

    def test_current_drive_failure_is_safe_to_show_in_schedule_notes(self):
        self.review.write({'state': 'failed', 'last_error_stage': 'drive_metadata',
                           'last_error_type': 'HTTP_404', 'error': 'INTERNAL_DRIVE_SENTINEL'})
        row, = self.page._get_values(self.teacher.name, str(self.week.number))['rows']
        self.assertIn('could not find or access', row['drive_errors'][0])
        self.assertNotIn('INTERNAL_DRIVE_SENTINEL', str(row))
        self.review.last_error_stage = 'inference'
        row, = self.page._get_values(self.teacher.name, str(self.week.number))['rows']
        self.assertFalse(row['drive_errors'])

    def test_schedule_exposes_only_current_short_teaching_note(self):
        self.session.write({'state': 'done', 'time_start': 17, 'time_end': 17.5})
        for planned, actual, severity, threshold in ((30, 19.5, 'danger', 20), (30, 20, 'warning', 25),
                                                     (30, 25, '', None), (60, 44.5, 'danger', 45),
                                                     (60, 45, 'warning', 50), (60, 50, '', None)):
            self.session.time_end = 17 + planned / 60
            self.review.teaching_minutes = actual
            for editor in (None, self.teacher):
                row = self.page._get_values(self.teacher.name, str(self.week.number), editor=editor)['rows'][0]
                self.assertEqual(row['teaching_note_severity'], severity)
                if threshold:
                    self.assertIn('Teaching under %s min' % threshold, row['teaching_note'])
                else:
                    self.assertFalse(row['teaching_note'])
        self.review.teaching_minutes = 49
        self.session.google_drive_url = 'https://drive.google.com/file/d/portal_review_changed/view'
        self.assertFalse(self.page._get_values(self.teacher.name, str(self.week.number))['rows'][0]['teaching_note'])

    def test_no_report_does_not_queue_an_analysis(self):
        self.review.unlink()
        before=self.env['edu.session.review'].search_count([])
        status,data=self.page._teacher_session_review(self.teacher.schedule_edit_token,self.session.id)
        self.assertEqual(status,200)
        self.assertEqual(data['state'],'missing')
        self.assertEqual(self.env['edu.session.review'].search_count([]),before)


@tagged('post_install','-at_install')
class TestTeacherReviewHttp(HttpCase):
    def test_private_modal_endpoint_requires_csrf_and_owner_token(self):
        week,teacher,other,session,review=fixtures(self.env)
        self.authenticate(None,None)
        response=self.url_open('/weekly-schedule/edit/'+teacher.schedule_edit_token+'?week='+str(week.number))
        self.assertEqual(response.status_code,200)
        tree=html.fromstring(response.content)
        button, = tree.xpath('//div[@class="lesson-notes"]//button[@class="session-review-button"]')
        self.assertIn('Session Review', button.text_content())
        self.assertNotIn('lesson-actions', response.text)
        score, = tree.xpath('//dl[@class="lesson-review-metrics"]/div[@data-review-metric="score"]/dd')
        self.assertEqual(score.text, session.ai_review_list_metrics['score'])
        self.assertEqual(score.get('data-severity'), 'warning')
        auth=tree.xpath('//form[@id="session-review-auth"]')[0]
        data={el.get('name'):el.get('value','') for el in auth.xpath('.//input')}
        data['session_id']=str(session.id)
        path='/weekly-schedule/session-review'
        self.assertEqual(self.url_open(path,data={k:v for k,v in data.items() if k!='csrf_token'}).status_code,400)
        response=self.url_open(path,data=data)
        self.assertEqual(response.status_code,200)
        self.assertEqual(response.json()['report']['score_total'],7.5)
        self.assertEqual(response.headers['Cache-Control'],'no-store')
        self.assertEqual(response.headers['Referrer-Policy'],'no-referrer')
        data['edit_token']=other.schedule_edit_token
        self.assertEqual(self.url_open(path,data=data).status_code,404)
        data['edit_token']='invalid'
        self.assertEqual(self.url_open(path,data=data).status_code,403)
        public=self.url_open('/weekly-schedule?teacher='+teacher.name+'&week='+str(week.number))
        self.assertNotIn('PRIVATE_REVIEW_SENTINEL',public.text)
        self.assertNotIn('session-review-auth',public.text)
        self.assertNotIn('lesson-review-metrics', public.text)
        buttons=html.fromstring(public.content).xpath('//button[@class="session-review-button"]')
        self.assertFalse(buttons)

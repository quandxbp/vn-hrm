"""Video ↔ roster ↔ attendance check for every finished AI report, whatever model wrote it
(approved 01/12/2026, shown in the 'Nhận xét' column of the session lists).

Each student of the report's roster must be confirmed in the video:
- attendance 'Có mặt' but not seen on screen (not_observed OR uncertain)  -> alert;
- attendance 'Vắng' but seen on screen                                  -> alert;
- a student of the centre who is NOT in this session read on screen      -> alert (Kim Worker only, 17.0.1.6.0+).
'Uncertain' is no longer silent. Nothing here changes attendance, payroll or the report itself.

Teacher calls (approved 02/12/2026, 17.0.1.7.0): a name said >= 2 times at least 1 minute apart in the
Kim Worker transcript confirms the student like an on-screen name; 'Vắng' + such calls is an alert.
Reports made before the worker sent ``spoken_students`` only kept the count in the observation comment,
so for them >= 2 calls is enough (the times were not stored).
"""
import re

from odoo import api, fields, models

OLD_SPOKEN = re.compile(r'gọi tên học sinh trong buổi \((\d+) lần')


def _spoken(review, observations):
    """{student key: {'count', 'confirmed', 'first_part', 'first_at'}} from the worker's teacher calls."""
    if isinstance(review.spoken_json, dict):
        return {i['key']: i for i in review.spoken_json.get('students') or [] if isinstance(i, dict) and i.get('key')}
    out = {}
    for key, obs in observations.items():
        match = OLD_SPOKEN.search(obs.get('comment') or '') if obs.get('attendance') == 'uncertain' else None
        if match:
            out[key] = {'count': int(match.group(1)), 'confirmed': int(match.group(1)) >= 2}
    return out


def _called_at(item):
    if item.get('first_part') and item.get('first_at'):
        return ' (lần đầu Phần %s · %s)' % (item['first_part'], item['first_at'])
    return ''


def _where(obs):
    if obs.get('first_observed_part') and obs.get('first_observed_at'):
        return ' (Phần %s · %s)' % (obs['first_observed_part'], obs['first_observed_at'])
    return ''


class SessionReviewStudentCheck(models.Model):
    _inherit = 'edu.session.review'

    other_students_json = fields.Json('Học sinh ngoài buổi thấy trên video', readonly=True, copy=False)
    spoken_json = fields.Json('Giáo viên gọi tên học sinh (Kim Worker)', readonly=True, copy=False)
    student_check = fields.Text('Đối chiếu video – điểm danh', compute='_compute_student_check', store=True)
    student_check_count = fields.Integer('Số mục cần kiểm tra học sinh', compute='_compute_student_check', store=True)

    @api.depends('state', 'result_json', 'roster_snapshot', 'other_students_json', 'spoken_json',
                 'session_id.attendee_ids.present', 'session_id.attendee_ids.student_id')
    def _compute_student_check(self):
        Student = self.env['edu.student'].sudo().with_context(active_test=False)
        for review in self:
            data = review.result_json if isinstance(review.result_json, dict) else {}
            observations = data.get('student_observations')
            if review.state != 'done' or not isinstance(observations, list) or not review.roster_snapshot:
                review.student_check, review.student_check_count = False, 0
                continue
            by_key = {o.get('student_key'): o for o in observations if isinstance(o, dict)}
            attendees = {'student_%s' % a.student_id.id: a for a in review.session_id.sudo().attendee_ids}
            readable = any(o.get('attendance') == 'present' for o in by_key.values())
            spoken = _spoken(review, by_key)
            lines, checked, by_voice = [], 0, 0
            for row in review.roster_snapshot or []:
                attendee = attendees.get(row.get('key'))
                if not attendee:
                    continue   # roster changed since the report: the report is already marked outdated
                checked += 1
                obs = by_key.get(row['key']) or {}
                seen = obs.get('attendance') == 'present'
                call = spoken.get(row['key']) or {}
                voice = bool(call.get('confirmed'))
                label = row.get('label') or row['key']
                if attendee.present and not seen and voice:
                    by_voice += 1
                elif attendee.present and not seen:
                    reason = ('không thấy tên trên video' if obs.get('attendance') == 'not_observed' else
                              'chưa xác nhận được trên video' if readable else
                              'chưa xác nhận được: video không đọc được ô tên nào, cần xem thủ công')
                    if call.get('count'):
                        reason += ' (giáo viên gọi tên %s lần, chưa đủ để xác nhận)' % call['count']
                    lines.append('%s — điểm danh có mặt nhưng %s.' % (label, reason))
                elif not attendee.present and seen:
                    lines.append('%s — điểm danh vắng nhưng thấy tên trên video%s.' % (label, _where(obs)))
                elif not attendee.present and voice:
                    lines.append('%s — điểm danh vắng nhưng giáo viên gọi tên %s lần trong buổi%s.'
                                 % (label, call['count'], _called_at(call)))
            for item in review.other_students_json or []:
                student = Student.browse(int(item['key'].split('_')[1])).exists()
                lines.append('%s — không có trong buổi này nhưng tên xuất hiện trên video ở %s khung hình, '
                             'từ Phần %s · %s.' % (student.display_name or item['key'], item['frames'],
                                                  item['first_part'], item['first_at']))
            review.student_check_count = len(lines)
            review.student_check = ('Cần kiểm tra %s mục:\n%s' % (len(lines), '\n'.join('• ' + l for l in lines))
                                    if lines else 'Đã đối chiếu %s học sinh: video khớp điểm danh%s.' % (
                                        checked, (' (%s em xác nhận qua việc giáo viên gọi tên)' % by_voice)
                                        if by_voice else ''))


class SessionStudentCheck(models.Model):
    _inherit = 'edu.session'

    ai_student_check = fields.Text(related='ai_review_id.student_check', groups='edu_gvnn.group_edu_manager')
    ai_student_check_count = fields.Integer(related='ai_review_id.student_check_count',
                                            groups='edu_gvnn.group_edu_manager')

    @api.depends('ai_review_id', 'ai_review_id.state', 'ai_review_id.source_current',
                 'ai_review_id.teaching_duration_warning', 'ai_review_id.teaching_minutes',
                 'ai_review_id.student_check_count', 'ai_review_id.student_check')
    def _compute_ai_review_list_status(self):
        super()._compute_ai_review_list_status()
        for session in self:
            review = session.ai_review_id
            status = session.ai_review_list_status
            count = review.student_check_count
            if not status or review.state != 'done' or not review.source_current or not count:
                continue
            duration = status.get('tone') == 'warning'
            session.ai_review_list_status = dict(
                status, tone='warning',
                icon=status.get('icon') if duration else 'fa-user-times',
                label=status.get('label') if duration else 'HS: %s' % count,
                caption='Cần kiểm tra · %s HS' % count,
                title='\n\n'.join(filter(None, [review.student_check, review.teaching_duration_warning if duration else ''])))

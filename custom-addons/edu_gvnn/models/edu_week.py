# -*- coding: utf-8 -*-
from datetime import timedelta

from odoo import api, fields, models
from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.osv import expression

# Ngày xa tuần cuối hơn mức này thì không tự tạo tuần, tránh sinh hàng loạt tuần khi gõ nhầm năm.
MAX_AUTO_GAP_DAYS = 90


class EduWeek(models.Model):
    """Tuần theo cách đánh số riêng của trung tâm (tuần 1 bắt đầu 10/10/2024), không phải tuần ISO."""
    _name = 'edu.week'
    _inherit = ['mail.thread']
    _description = 'Tuần'
    _order = 'number desc'

    name = fields.Char('Tên', compute='_compute_name', store=True)
    number = fields.Integer('Số tuần', required=True)
    date_from = fields.Date('Từ ngày', required=True)
    date_to = fields.Date('Đến ngày', required=True)
    is_locked = fields.Boolean('Đã khóa', default=False, copy=False, readonly=True, tracking=True)
    locked_by = fields.Many2one('res.users', 'Người khóa', readonly=True, copy=False)
    locked_at = fields.Datetime('Thời điểm khóa', readonly=True, copy=False)
    session_ids = fields.One2many('edu.session', 'week_id', string='Buổi học', readonly=True)
    session_count = fields.Integer('Tổng buổi', compute='_compute_overview')
    taught_count = fields.Integer('Đã dạy', compute='_compute_overview')
    cancelled_count = fields.Integer('Nghỉ buổi', compute='_compute_overview')
    overview = fields.Json('Tổng quan tuần', compute='_compute_overview')

    @api.depends('session_ids', 'session_ids.state', 'session_ids.teacher_id',
                 'session_ids.teacher_id.name', 'session_ids.time_start', 'session_ids.time_end',
                 'session_ids.attendee_ids', 'session_ids.attendee_ids.present',
                 'session_ids.youtube_url', 'session_ids.recording_part_ids',
                 'session_ids.recording_part_ids.youtube_url')
    def _compute_overview(self):
        # Read with the caller's permissions; no salary data and no persisted summary rows.
        persisted_ids = [week.id for week in self if isinstance(week.id, int)]
        sessions = self.env['edu.session'].search([('week_id', 'in', persisted_ids)])
        by_week = {week.id: sessions.browse() for week in self}
        for session in sessions:
            by_week[session.week_id.id] |= session
        for week in self:
            lessons = by_week[week.id]
            teachers = {}
            present = absent = missing_youtube = taught_minutes = 0
            for lesson in lessons:
                teacher = lesson.teacher_id
                row = teachers.setdefault(teacher.id, {
                    'id': teacher.id, 'name': teacher.display_name, 'total': 0,
                    'taught': 0, 'cancelled': 0, 'absent_sessions': 0,
                    'present_students': 0, 'absent_students': 0, 'minutes': 0})
                row['total'] += 1
                if lesson.state == 'cancel':
                    row['cancelled'] += 1
                    continue
                if lesson.state != 'done':
                    continue
                row['taught'] += 1
                minutes = round(((lesson.time_end - lesson.time_start) * 60) % 1440, 2) if (
                    lesson.time_start or lesson.time_end) else 0
                row['minutes'] += minutes
                taught_minutes += minutes
                attendance = lesson.attendee_ids
                count_present = sum(bool(attendee.present) for attendee in attendance)
                count_absent = len(attendance) - count_present
                row['present_students'] += count_present
                row['absent_students'] += count_absent
                row['absent_sessions'] += bool(count_absent)
                present += count_present
                absent += count_absent
                missing_youtube += bool(lesson.video_warning)
            week.session_count = len(lessons)
            week.taught_count = sum(row['taught'] for row in teachers.values())
            week.cancelled_count = sum(row['cancelled'] for row in teachers.values())
            week.overview = {
                'total': week.session_count, 'taught': week.taught_count,
                'cancelled': week.cancelled_count, 'teacher_count': len(teachers),
                'present_students': present, 'absent_students': absent,
                'missing_youtube': missing_youtube, 'minutes': round(taught_minutes, 2),
                'teachers': sorted(teachers.values(), key=lambda row: row['name']),
            }

    def action_view_sessions(self, teacher_id=False):
        self.ensure_one()
        self.check_access_rights('read')
        self.check_access_rule('read')
        action = self.env['ir.actions.actions']._for_xml_id('edu_gvnn.action_edu_session')
        action['domain'] = [('week_id', '=', self.id)]
        if teacher_id:
            action['domain'].append(('teacher_id', '=', int(teacher_id)))
        action['context'] = {'default_week_id': self.id, 'search_default_group_date': 1}
        return action

    def _session_domain(self):
        return expression.OR([domain for week in self for domain in (
            [('week_id', '=', week.id)],
            [('date', '>=', week.date_from), ('date', '<=', week.date_to)])])

    @api.model
    def _check_unlocked(self, dates=(), week_ids=()):
        domains = [[('id', 'in', list(week_ids))]] if week_ids else []
        domains += [[('date_from', '<=', date), ('date_to', '>=', date)] for date in set(dates) if date]
        weeks = self.sudo().search(expression.OR(domains)) if domains else self.browse()
        if weeks:
            self.env.cr.execute('SELECT id FROM edu_week WHERE id IN %s ORDER BY id FOR SHARE', [tuple(weeks.ids)])
            weeks.invalidate_recordset(['is_locked'])
            if any(weeks.mapped('is_locked')):
                raise UserError('Tuần đã khóa. Hãy nhờ Quản lý mở khóa tuần trước khi thay đổi buổi học.')

    def _check_lock_ready(self):
        """Video/AI addons extend this to protect work already in flight."""

    def action_lock(self):
        return self.write({'is_locked': True})

    def action_unlock(self):
        return self.write({'is_locked': False})

    @api.model_create_multi
    def create(self, vals_list):
        if any(vals.get('is_locked') or vals.get('locked_by') or vals.get('locked_at') for vals in vals_list):
            raise UserError('Tạo tuần trước, sau đó dùng nút Khóa tuần.')
        return super().create(vals_list)

    def write(self, vals):
        if self:
            self.env.cr.execute('SELECT id FROM edu_week WHERE id IN %s ORDER BY id FOR UPDATE', [tuple(sorted(self.ids))])
            self.invalidate_recordset(['is_locked'])
        if {'locked_by', 'locked_at'} & set(vals):
            raise UserError('Thông tin người khóa được hệ thống tự ghi.')
        if set(vals) - {'is_locked'} and any(self.mapped('is_locked')):
            raise UserError('Hãy mở khóa tuần trước khi thay đổi thông tin tuần.')
        if 'is_locked' in vals:
            if not self.env.user.has_group('edu_gvnn.group_edu_manager'):
                raise AccessError('Chỉ Quản lý được khóa hoặc mở khóa tuần.')
            if set(vals) != {'is_locked'}:
                raise UserError('Khóa/mở khóa tuần là thao tác riêng.')
            if vals['is_locked']:
                self._check_lock_ready()
            vals = dict(vals, locked_by=self.env.uid if vals['is_locked'] else False,
                        locked_at=fields.Datetime.now() if vals['is_locked'] else False)
        return super().write(vals)

    def unlink(self):
        if self:
            self.env.cr.execute('SELECT id FROM edu_week WHERE id IN %s ORDER BY id FOR UPDATE', [tuple(sorted(self.ids))])
            self.invalidate_recordset(['is_locked'])
        if any(self.mapped('is_locked')):
            raise UserError('Không thể xóa tuần đã khóa.')
        return super().unlink()

    _sql_constraints = [
        ('number_uniq', 'unique(number)', 'Số tuần đã tồn tại.'),
    ]

    @api.depends('number', 'date_from', 'date_to')
    def _compute_name(self):
        for week in self:
            if week.date_from and week.date_to:
                week.name = 'Tuần %s (%s - %s)' % (
                    week.number, week.date_from.strftime('%d/%m'), week.date_to.strftime('%d/%m/%Y'))
            else:
                week.name = 'Tuần %s' % week.number

    @api.constrains('date_from', 'date_to')
    def _check_dates(self):
        for week in self:
            if week.date_from > week.date_to:
                raise ValidationError('Ngày bắt đầu phải trước hoặc bằng ngày kết thúc.')
            overlap = self.search_count([
                ('id', '!=', week.id),
                ('date_from', '<=', week.date_to),
                ('date_to', '>=', week.date_from),
            ])
            if overlap:
                raise ValidationError('Khoảng ngày của tuần bị trùng với tuần khác.')

    @api.model
    def _get_week(self, date, create=True):
        """Tuần chứa `date`. Nếu `date` sau tuần cuối thì tự tạo các tuần nối tiếp (thứ Hai đến Chủ nhật).

        Ngày nằm trước tuần đầu hoặc trong khoảng trống giữa các tuần thì trả về rỗng, người dùng phải tạo tuần.
        """
        week = self.search([('date_from', '<=', date), ('date_to', '>=', date)], limit=1)
        if week or not create:
            return week
        last = self.search([], order='date_to desc', limit=1)
        if not last or date <= last.date_to or (date - last.date_to).days > MAX_AUTO_GAP_DAYS:
            return week
        Week = self.sudo()
        number, start = last.number, last.date_to + timedelta(days=1)
        while True:
            number += 1
            end = start + timedelta(days=6)
            week = Week.create({'number': number, 'date_from': start, 'date_to': end})
            if end >= date:
                return week
            start = end + timedelta(days=1)

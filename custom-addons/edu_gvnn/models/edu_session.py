# -*- coding: utf-8 -*-
import math

from odoo import api, fields, models
from odoo.exceptions import UserError, ValidationError
from markupsafe import Markup
from ..tools import BILLING_UNIT_AMOUNT, youtube_recording_url

WEEKDAYS = ['MON', 'TUE', 'WED', 'THU', 'FRI', 'SAT', 'SUN']


class EduSession(models.Model):
    _name = 'edu.session'
    _description = 'Buổi học'
    _inherit = ['mail.thread', 'edu.currency.mixin']
    _order = 'date desc, time_start desc, id desc'

    date = fields.Date('Ngày', required=True, default=fields.Date.context_today, index=True, tracking=True)
    week_id = fields.Many2one(
        'edu.week', 'Tuần', compute='_compute_week', store=True, readonly=False, index=True, tracking=True)
    week_locked = fields.Boolean(related='week_id.is_locked', string='Tuần đã khóa', readonly=True)
    weekday = fields.Selection(
        [(d, d) for d in WEEKDAYS], string='Thứ', compute='_compute_weekday', store=True)
    session_type = fields.Selection(
        [('lesson', 'Buổi học'), ('testing', 'Buổi testing')],
        string='Loại buổi', required=True, default='lesson', index=True, tracking=True)
    teacher_id = fields.Many2one('edu.teacher', 'Giáo viên', required=True, index=True, tracking=True)
    class_ids = fields.Many2many(
        'edu.class', 'edu_session_class_rel', 'session_id', 'class_id', 'Lớp (dữ liệu cũ)',
        readonly=True, tracking=True)
    time_start = fields.Float('Giờ bắt đầu', tracking=True)
    time_end = fields.Float('Giờ kết thúc', tracking=True)
    minutes = fields.Float('Thời lượng tham khảo (phút)', compute='_compute_minutes', store=True,
                          readonly=False, tracking=True,
                          help='Tính từ giờ bắt đầu/kết thúc. Không dùng để tính học phí hoặc lương.')
    student_hours = fields.Float(
        'Giờ tính cho học viên', default=0.5, tracking=True,
        help='Giáo vụ nhập. Tiền thu mỗi học viên có mặt = số nhập × 200.000đ. 0,5 = 100.000đ; không phụ thuộc thời lượng.')
    teacher_hours = fields.Float(
        'Giờ tính cho giáo viên', default=0.5, tracking=True,
        help='Giáo vụ nhập. Tiền trả giáo viên = số nhập × đơn giá riêng theo ngày và số học viên có mặt. 0,5 nhận nửa đơn giá 1,0.')
    pay_teacher_when_absent = fields.Boolean('Vẫn trả lương GV', default=False, copy=False, tracking=True,
        help='Bật cho buổi vẫn phải trả giáo viên dù học viên vắng hết hoặc buổi được đánh dấu Nghỉ. '
             'Khi đó dùng số học viên trong lịch để chọn giá 1:1/1:2, nhân giờ GV nhập. Không thu học phí học viên vắng.')
    student_amount = fields.Monetary('Tiền thu mỗi học viên có mặt', compute='_compute_student_amount', groups='edu_gvnn.group_edu_manager')
    state = fields.Selection(
        [('planned', 'Chưa dạy'), ('done', 'Đã dạy'), ('cancel', 'Nghỉ buổi học')],
        string='Trạng thái', required=True, default='planned', copy=False, index=True, tracking=True)
    attendee_ids = fields.One2many('edu.session.attendee', 'session_id', 'Học viên')
    student_ids = fields.Many2many(
        'edu.student', string='Học viên', compute='_compute_student_ids',
        search='_search_student_ids',
        help='Học viên trong lịch, bao gồm học viên vắng.')
    student_names = fields.Char('Danh sách học viên', compute='_compute_student_names')
    student_badge_data = fields.Json('Thông tin hiển thị học viên', compute='_compute_student_badge_data')

    @api.depends('attendee_ids.student_id')
    def _compute_student_ids(self):
        for session in self:
            session.student_ids = session.attendee_ids.student_id

    @api.model
    def _search_student_ids(self, operator, value):
        return [('attendee_ids.student_id', operator, value)]

    @api.depends('attendee_ids.student_id.name_vi', 'attendee_ids.student_id.name_en', 'attendee_ids.present')
    def _compute_student_badge_data(self):
        for session in self:
            session.student_badge_data = [{
                'id': attendee.student_id.id,
                'name': attendee.student_id.name_vi or '',
                'english': attendee.student_id.name_en or '',
                'present': attendee.present,
            } for attendee in session.attendee_ids]
    completion_note = fields.Char('Hoàn thành / ghi chú nhanh', tracking=True)
    note = fields.Text('Ghi chú', tracking=True)
    google_drive_url = fields.Char(
        'Link video Google Drive', copy=False, tracking=True,
        help='Link video gốc do giáo viên gửi sau buổi học.')
    youtube_url = fields.Char(
        'Link video YouTube', copy=False, tracking=True,
        help='Link video buổi học sau khi được đăng lên YouTube.')
    recording_part_ids = fields.One2many(
        'edu.session.recording.part', 'session_id', 'Các đoạn video bổ sung', copy=False)
    payroll_video_links = fields.Json('Link Video', compute='_compute_payroll_video_links',
                                     groups='edu_gvnn.group_edu_manager')
    video_warning = fields.Selection([
        ('youtube', 'Thiếu video: YouTube'),
    ], string='Cảnh báo video', compute='_compute_video_warning', search='_search_video_warning',
        help='Tô hồng buổi đã dạy khi thiếu link YouTube ở bất kỳ phần video nào.')

    @api.depends('state', 'youtube_url', 'recording_part_ids', 'recording_part_ids.youtube_url')
    def _compute_video_warning(self):
        for session in self:
            warning = False
            if session.state == 'done':
                missing_youtube = not (session.youtube_url or '').strip() or any(
                    not (part.youtube_url or '').strip() for part in session.recording_part_ids)
                if missing_youtube:
                    warning = 'youtube'
            session.video_warning = warning

    @api.model
    def _search_video_warning(self, operator, value):
        if operator not in ('=', '!=', 'in', 'not in'):
            raise NotImplementedError('Unsupported video warning search operator: %s' % operator)
        values = value if operator in ('in', 'not in') else [value]
        missing, clear = 'youtube' in values, False in values
        if operator in ('!=', 'not in'):
            missing, clear = not missing, not clear
        if missing == clear:
            return [] if missing else [('id', '=', 0)]
        self.flush_model(['state', 'youtube_url'])
        self.env['edu.session.recording.part'].flush_model(['session_id', 'youtube_url'])
        # Only read matching IDs; the outer ORM search still applies access rules.
        # Match whitespace-only links as the compute does, including extra parts.
        self.env.cr.execute(r"""
            SELECT session.id FROM edu_session session
            WHERE session.state = 'done' AND (
                COALESCE(session.youtube_url, '') !~ %s OR EXISTS (
                    SELECT 1 FROM edu_session_recording_part part
                    WHERE part.session_id = session.id
                      AND COALESCE(part.youtube_url, '') !~ %s
                )
            )
        """, [r'\S', r'\S'])
        return [('id', 'in' if missing else 'not in', [row[0] for row in self.env.cr.fetchall()])]

    def _recording_parts(self):
        self.ensure_one()
        return [{'id': 0, 'number': 1, 'drive': self.google_drive_url or '', 'youtube': self.youtube_url or ''}] + [
            {'id': p.id, 'number': p.number, 'drive': p.google_drive_url or '', 'youtube': p.youtube_url or ''}
            for p in self.recording_part_ids.sorted('number')]

    @api.depends('google_drive_url', 'youtube_url', 'recording_part_ids.number',
                 'recording_part_ids.google_drive_url', 'recording_part_ids.youtube_url')
    def _compute_payroll_video_links(self):
        drive_link = self.env['edu.public.schedule']._drive_link
        for session in self:
            links = {'drive': [], 'youtube': []}
            for part in session._recording_parts():
                drive_url = drive_link(part['drive'])
                youtube_url = youtube_recording_url(part['youtube'])
                if drive_url:
                    links['drive'].append({'number': part['number'], 'url': drive_url})
                if youtube_url:
                    links['youtube'].append({'number': part['number'], 'url': youtube_url})
            session.payroll_video_links = links

    # Retained for historical Excel compatibility; current UI uses the Video tab.
    recording_url = fields.Char('Recording (Excel cũ)', tracking=True,
        help='Dữ liệu tương thích Excel cũ. Dùng Link video Google Drive / YouTube cho buổi học mới.')
    video_posted = fields.Boolean('Đã đăng video (Excel cũ)', tracking=True,
        help='Dấu đánh đăng video trong Excel cũ; không phải trạng thái upload YouTube hiện tại.')
    extra_participants = fields.Char('Người tham gia khác', tracking=True)
    paid = fields.Boolean('Đã chốt lương', copy=False, readonly=True, tracking=True)
    period_id = fields.Many2one(
        'edu.payroll.period', 'Kỳ lương', compute='_compute_period', groups='edu_gvnn.group_edu_manager')
    locked = fields.Boolean('Tháng đã chốt', compute='_compute_period')
    import_key = fields.Char('Khoá import', copy=False, index=True)

    _sql_constraints = [
        ('import_key_uniq', 'unique(import_key)', 'Buổi học này đã được import.'),
    ]

    def _log_related_change(self, title, before=None, after=None):
        """Keep attendance and recording edits in their session's history."""
        self.ensure_one()
        if self.env.context.get('tracking_disable') or self.env.context.get('mail_notrack'):
            return
        before, after = before or {}, after or {}
        lines = [
            Markup('<li><strong>%s</strong>: %s → %s</li>') % (
                label, before.get(label, '—'), after.get(label, '—'))
            for label in dict.fromkeys([*before, *after])
            if before.get(label) != after.get(label)
        ]
        if lines:
            self.check_access_rights('write')
            self.check_access_rule('write')
            self._message_log(
                body=Markup('<p>%s</p><ul>%s</ul>') % (title, Markup('').join(lines)),
            )

    @api.model
    def _migrate_legacy_recordings(self):
        self.flush_model(['youtube_url', 'recording_url'])
        self.env.cr.execute("""
            SELECT id, recording_url FROM edu_session
            WHERE COALESCE(youtube_url, '') = '' AND COALESCE(recording_url, '') <> ''
        """)
        count = 0
        for session_id, recording in self.env.cr.fetchall():
            url = youtube_recording_url(recording)
            if url:
                # Metadata only: retain legacy values, bypass payroll writes and any upload hooks.
                self.env.cr.execute("""UPDATE edu_session SET youtube_url = %s
                    WHERE id = %s AND COALESCE(youtube_url, '') = ''""", [url, session_id])
                count += self.env.cr.rowcount
        self.invalidate_model(['youtube_url'])
        return count
    teacher_rate = fields.Monetary(
        'Đơn giá GV áp dụng (mỗi 1,0)', copy=False, readonly=True, tracking=True, groups='edu_gvnn.group_edu_manager')
    present_student_count = fields.Integer('Học viên có mặt', compute='_compute_teacher_pricing')
    teacher_rate_type = fields.Selection([
        ('single', '1:1'), ('pair', '1:2'), ('none', 'Không có học viên'), ('testing', 'Speaking Test')],
        string='Loại lớp tính lương', compute='_compute_teacher_pricing')
    paid_hours = fields.Float('Giờ được tính tiền', compute='_compute_paid_hours', store=True, tracking=True)
    teacher_amount = fields.Monetary(
        'Tiền trả giáo viên', compute='_compute_teacher_amount', store=True,
        groups='edu_gvnn.group_edu_manager', tracking=True)
    student_hours_preview_rate = fields.Monetary(
        'Tiền dự kiến cho mỗi 1,0 giờ học viên', compute='_compute_student_hours_preview_rate',
        groups='edu_gvnn.group_edu_manager')
    teacher_hours_preview_rate = fields.Monetary(
        'Tiền dự kiến cho mỗi 1,0 giờ GV', compute='_compute_teacher_hours_preview_rate',
        groups='edu_gvnn.group_edu_manager')
    warning = fields.Selection(
        [('ok', 'OK'), ('zero_hours', 'Hệ số trả GV = 0'), ('no_rate', 'Chưa có đơn giá'),
         ('duplicate', 'Trùng buổi'), ('no_student', 'Thiếu học viên')],
        string='Cảnh báo', compute='_compute_warning', store=True, index=True)

    @api.depends('date')
    def _compute_week(self):
        Week = self.env['edu.week']
        for rec in self:
            rec.week_id = Week._get_week(rec.date) if rec.date else False

    @api.depends('date', 'paid')
    def _compute_period(self):
        Period = self.env['edu.payroll.period'].sudo()
        for rec in self:
            period = Period.search([('date_from', '<=', rec.date), ('date_to', '>=', rec.date)], limit=1) \
                if rec.date else Period
            rec.period_id = period
            rec.locked = bool(period) and period.state == 'locked'

    @api.depends('date')
    def _compute_weekday(self):
        for rec in self:
            rec.weekday = WEEKDAYS[rec.date.weekday()] if rec.date else False

    @api.depends('time_start', 'time_end')
    def _compute_minutes(self):
        for rec in self:
            diff = ((rec.time_end - rec.time_start) * 60) % 1440 if (rec.time_start or rec.time_end) else 0
            rec.minutes = round(diff, 2) if diff > 0 else 30.0

    @api.constrains('student_hours', 'teacher_hours')
    def _check_factors(self):
        for rec in self:
            if any(not math.isfinite(value) or value < 0
                   for value in (rec.student_hours, rec.teacher_hours)):
                raise ValidationError('Giờ tính cho học viên và giáo viên phải là số không âm.')

    @api.depends('student_hours', 'state', 'session_type')
    def _compute_student_amount(self):
        for rec in self:
            rec.student_amount = rec.student_hours * BILLING_UNIT_AMOUNT if (
                rec.state == 'done' and rec.session_type == 'lesson') else 0.0

    @api.depends('state', 'session_type')
    def _compute_student_hours_preview_rate(self):
        for rec in self:
            rec.student_hours_preview_rate = BILLING_UNIT_AMOUNT if (
                rec.state in ('planned', 'done') and rec.session_type == 'lesson') else 0.0

    @api.depends('attendee_ids.student_id', 'attendee_ids.present')
    def _compute_student_names(self):
        for rec in self:
            rec.student_names = ', '.join(
                a.student_id.name + ('' if a.present else ' (nghỉ)') for a in rec.attendee_ids)

    @api.constrains('pay_teacher_when_absent', 'attendee_ids', 'session_type')
    def _check_teacher_absence_payment(self):
        if any(rec.pay_teacher_when_absent and rec.session_type == 'lesson' and not rec.attendee_ids for rec in self):
            raise ValidationError('Hãy giữ học viên trong danh sách lịch và đánh vắng để xác định giá 1:1/1:2 khi vẫn trả lương GV.')

    @api.depends('state', 'session_type', 'teacher_hours', 'attendee_ids.present', 'pay_teacher_when_absent')
    def _compute_paid_hours(self):
        for rec in self:
            rec.paid_hours = rec.teacher_hours if rec._can_pay_teacher_hours(rec.state) else 0.0

    def _can_pay_teacher_hours(self, state):
        self.ensure_one()
        if state == 'planned':
            return False
        if self.pay_teacher_when_absent and self.session_type == 'lesson':
            return True
        return state == 'done' and (
            self.session_type == 'testing' or any(self.attendee_ids.mapped('present')))

    @api.depends('paid_hours', 'teacher_rate', 'paid')
    def _compute_teacher_amount(self):
        for rec in self:
            rec.teacher_amount = rec.paid_hours * rec.teacher_rate

    @api.depends('teacher_rate', 'teacher_id', 'date', 'state', 'session_type',
                 'attendee_ids.present', 'pay_teacher_when_absent')
    def _compute_teacher_hours_preview_rate(self):
        for rec in self:
            state = 'done' if rec.state == 'planned' else rec.state
            rec.teacher_hours_preview_rate = 0.0
            if not rec._can_pay_teacher_hours(state):
                continue
            rate = rec.teacher_rate
            if not isinstance(rec.id, int) and rec.teacher_id:
                # An inline draft can already contain changes that will refresh the rate on save.
                rate = rec.teacher_id._get_rate(rec.date,
                    student_count=rec._teacher_pricing_student_count(), session_type=rec.session_type)
            rec.teacher_hours_preview_rate = rate

    def _teacher_pricing_student_count(self):
        self.ensure_one()
        count = len(self.attendee_ids.filtered('present'))
        if self.pay_teacher_when_absent and self.session_type == 'lesson' and (not count or self.state == 'cancel'):
            return len(self.attendee_ids)
        return count

    @api.depends('attendee_ids.present', 'session_type', 'state', 'pay_teacher_when_absent')
    def _compute_teacher_pricing(self):
        for rec in self:
            rec.present_student_count = len(rec.attendee_ids.filtered('present'))
            count = rec._teacher_pricing_student_count()
            rec.teacher_rate_type = 'testing' if rec.session_type == 'testing' else (
                'pair' if count >= 2 else 'single' if count else 'none')

    @api.depends('state', 'session_type', 'date', 'teacher_id', 'time_start', 'time_end',
                 'teacher_hours', 'teacher_rate', 'attendee_ids', 'pay_teacher_when_absent')
    def _compute_warning(self):
        for rec in self:
            rid = rec._origin.id
            if rec.state == 'cancel' and not rec.pay_teacher_when_absent:
                rec.warning = 'ok'
            elif rec.teacher_hours <= 0:
                rec.warning = 'zero_hours'
            elif not rec.teacher_rate:
                rec.warning = 'no_rate'
            elif (rec.time_start or rec.time_end) and self.search_count(
                    [('date', '=', rec.date), ('teacher_id', '=', rec.teacher_id.id),
                     ('time_start', '=', rec.time_start), ('state', '=', 'done')]
                    + ([('id', '<', rid)] if rid else [])):
                rec.warning = 'duplicate'
            elif rec.session_type == 'lesson' and not rec.attendee_ids:
                rec.warning = 'no_student'
            else:
                rec.warning = 'ok'

    @api.depends('date', 'teacher_id')
    def _compute_display_name(self):
        for rec in self:
            rec.display_name = '%s - %s' % (
                rec.date.strftime('%d/%m/%Y') if rec.date else '', rec.teacher_id.name or '')

    @api.constrains('session_type', 'attendee_ids')
    def _check_session_type(self):
        for rec in self:
            if rec.session_type == 'lesson' and len(rec.attendee_ids) > 2:
                raise ValidationError('Buổi học thường chỉ có tối đa 2 học viên.')
            if rec.session_type == 'testing' and rec.attendee_ids:
                raise ValidationError('Buổi testing không nhập danh sách học viên.')

    @api.model_create_multi
    def create(self, vals_list):
        self.env['edu.week']._check_unlocked(
            [fields.Date.to_date(vals.get('date') or fields.Date.context_today(self)) for vals in vals_list],
            [vals['week_id'] for vals in vals_list if vals.get('week_id')])
        for vals in vals_list:
            self._check_period_open(vals.get('date') or fields.Date.context_today(self))
        sessions = super().create(vals_list)
        sessions._update_teacher_rate()
        return sessions

    def write(self, vals):
        self._check_week_unlocked(
            [fields.Date.to_date(vals['date'])] if vals.get('date') else [],
            [vals['week_id']] if vals.get('week_id') else [])
        if not self.env.context.get('edu_payroll_internal'):
            self._check_not_locked()
            if vals.get('date'):
                self._check_period_open(vals['date'])
        new_state = vals.get('state')
        changing_attendance = self.browse()
        if new_state:
            changing_attendance = self.filtered(
                lambda session: session.state != new_state and 'cancel' in (session.state, new_state))
        res = super().write(vals)
        if changing_attendance:
            attendees = changing_attendance.attendee_ids
            if new_state == 'cancel':
                # Keep the roster and remember which checkboxes to restore if the lesson is reopened.
                attendees.filtered('present').write({'present': False, 'present_before_cancel': True})
            else:
                attendees.filtered('present_before_cancel').write({'present': True, 'present_before_cancel': False})
        if {'teacher_id', 'date', 'session_type', 'attendee_ids', 'state', 'pay_teacher_when_absent'} & set(vals) and 'teacher_rate' not in vals:
            self.filtered(lambda s: not s.paid)._update_teacher_rate()
        return res

    def unlink(self):
        self._check_week_unlocked()
        self._check_not_locked()
        return super().unlink()

    def _check_not_locked(self):
        if any(self.mapped('paid')):
            raise UserError('Buổi học thuộc kỳ lương đã chốt, không thể sửa. Admin có thể mở khoá kỳ lương.')

    def _check_week_unlocked(self, extra_dates=(), extra_week_ids=()):
        # Independent of sudo/payroll context: neither can bypass a weekly lock.
        persisted = self.filtered(lambda session: isinstance(session.id, int))
        if persisted:
            persisted.flush_recordset(['date', 'week_id'])
            self.env.cr.execute('SELECT id FROM edu_session WHERE id IN %s ORDER BY id FOR UPDATE',
                                [tuple(sorted(persisted.ids))])
            persisted.invalidate_recordset(['date', 'week_id'])
        self.env['edu.week']._check_unlocked(
            list(self.mapped('date')) + list(extra_dates),
            self.mapped('week_id').ids + list(extra_week_ids))

    @api.model
    def _check_period_open(self, date):
        if self.env['edu.payroll.period'].sudo().search_count([
                ('state', '=', 'locked'), ('date_from', '<=', date), ('date_to', '>=', date)]):
            raise UserError('Tháng của ngày %s đã chốt lương, không thêm hoặc chuyển buổi học vào tháng này.' % date)

    def _update_teacher_rate(self):
        """Refresh open lessons only; closed months retain the captured unit price."""
        for rec in self.filtered(lambda s: not s.paid and not s.locked and not s.week_locked):
            rec._check_teacher_absence_payment()
            rate = rec.teacher_id._get_rate(rec.date, student_count=rec._teacher_pricing_student_count(),
                                            session_type=rec.session_type)
            if rec.sudo().teacher_rate != rate:
                rec.sudo().write({'teacher_rate': rate})

    @api.model
    def _recompute_rates(self, teacher, date_from):
        """Tính lại đơn giá cho các buổi chưa trả lương của GV từ `date_from`, khi lịch sử đơn giá đổi."""
        self.sudo().search([
            ('teacher_id', '=', teacher.id), ('date', '>=', date_from), ('paid', '=', False),
        ])._update_teacher_rate()

    def action_cancel(self):
        self.write({'state': 'cancel'})

    def action_restore(self):
        self.write({'state': 'planned'})

    def action_confirm_taught(self):
        if not self:
            raise UserError('Hãy chọn các buổi học cần xác nhận Đã dạy.')
        pending = self.filtered(lambda session: session.state == 'planned')
        # Validate the whole selection before writing: never partially confirm a locked batch.
        pending._check_week_unlocked()
        pending._check_not_locked()
        pending.write({'state': 'done'})
        return {'type': 'ir.actions.client', 'tag': 'reload'}

    def action_set_planned(self):
        self.write({'state': 'planned'})

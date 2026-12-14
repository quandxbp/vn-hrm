# -*- coding: utf-8 -*-
from urllib.parse import urlsplit, urlencode
import secrets

from odoo import api, fields, models
from odoo.exceptions import ValidationError

from ..tools import BILLING_UNIT_AMOUNT, normalize_name


class EduTeacher(models.Model):
    _name = 'edu.teacher'
    _description = 'Giáo viên'
    _inherit = ['mail.thread', 'image.mixin', 'edu.currency.mixin']
    _order = 'name'

    image_1920 = fields.Image(string='Avatar')

    name = fields.Char('Tên giáo viên', required=True, tracking=True)
    code = fields.Char('Mã')
    teacher_type = fields.Selection(
        [('agency', 'Qua Agency'), ('direct', 'Làm trực tiếp')],
        string='Loại giáo viên', required=True, default='agency', tracking=True)
    agency_id = fields.Many2one('res.partner', 'Agency', tracking=True)
    phone = fields.Char('Điện thoại')
    email = fields.Char('Email')
    teaching_title = fields.Selection(
        [('mr', 'Thầy'), ('ms', 'Cô')], string='Danh xưng', tracking=True,
        help='Dùng trong lịch học gửi Zalo. Chưa chọn thì hiển thị GV.')
    meeting_url = fields.Char(
        'Link học', tracking=True, help='Link Google Meet hoặc Zoom của giáo viên, bắt đầu bằng https://.')
    public_schedule_url = fields.Char(
        'Link lịch dạy công khai', compute='_compute_public_schedule_url',
        help='Bất kỳ ai có link đều có thể xem lịch, tên học sinh và link video Google Drive mà không cần đăng nhập.')
    schedule_edit_token = fields.Char(copy=False, readonly=True, index=True,
                                     groups='edu_gvnn.group_edu_manager')
    schedule_edit_url = fields.Char(
        'Link cập nhật Recording', compute='_compute_schedule_edit_url',
        groups='edu_gvnn.group_edu_manager',
        help='Link riêng cho giáo viên cập nhật video và xem điểm danh. Chỉ chia sẻ với đúng giáo viên.')

    @api.depends('schedule_edit_token')
    def _compute_schedule_edit_url(self):
        base = self.env['ir.config_parameter'].sudo().get_param('web.base.url', '').rstrip('/')
        for teacher in self:
            teacher.schedule_edit_url = (base + '/weekly-schedule/edit/' + teacher.schedule_edit_token) \
                if teacher.schedule_edit_token else False

    @api.model
    def _ensure_schedule_edit_tokens(self):
        for teacher in self.sudo().with_context(active_test=False).search([('schedule_edit_token', '=', False)]):
            teacher.schedule_edit_token = secrets.token_urlsafe(32)

    @api.depends('name')
    def _compute_public_schedule_url(self):
        base = self.env['ir.config_parameter'].sudo().get_param('web.base.url', '').rstrip('/')
        for teacher in self:
            teacher.public_schedule_url = (base + '/weekly-schedule?' + urlencode({'teacher': teacher.name.casefold()})) \
                if teacher.name else False

    note = fields.Text('Ghi chú')
    active = fields.Boolean('Đang hoạt động', default=True)
    rate_ids = fields.One2many(
        'edu.teacher.rate', 'teacher_id', 'Lịch sử đơn giá',
        groups='edu_gvnn.group_edu_manager')
    current_rate = fields.Monetary(
        'Giá 1:1 hiện tại (mỗi 1,0)', compute='_compute_current_rate',
        groups='edu_gvnn.group_edu_manager')
    current_rate_pair = fields.Monetary(
        'Giá 1:2 hiện tại (mỗi 1,0)', compute='_compute_current_rate',
        groups='edu_gvnn.group_edu_manager')
    current_rate_testing = fields.Monetary(
        'Giá Speaking Test hiện tại (mỗi 1,0)', compute='_compute_current_rate',
        groups='edu_gvnn.group_edu_manager')

    _sql_constraints = [
        ('schedule_edit_token_uniq', 'unique(schedule_edit_token)', 'Schedule editing token must be unique.'),
        ('name_uniq', 'unique(name)', 'Tên giáo viên đã tồn tại.'),
    ]

    @api.depends('rate_ids.date_from', 'rate_ids.rate', 'rate_ids.rate_pair', 'rate_ids.rate_testing')
    def _compute_current_rate(self):
        today = fields.Date.context_today(self)
        for teacher in self:
            teacher.current_rate = teacher._get_rate(today)
            teacher.current_rate_pair = teacher._get_rate(today, student_count=2)
            teacher.current_rate_testing = teacher._get_rate(today, session_type='testing')

    def _get_rate(self, date, student_count=1, session_type='lesson'):
        """Teacher-specific effective rate; money for each 1.0 entered by office staff."""
        self.ensure_one()
        date = fields.Date.to_date(date)
        rate = self.env['edu.teacher.rate'].sudo().search([
            ('teacher_id', '=', self.id), ('date_from', '<=', date)], order='date_from desc,id desc', limit=1) if date else False
        if rate:
            if session_type == 'testing':
                return rate.rate_testing
            return rate.rate_pair if student_count >= 2 else rate.rate
        # The new policy starts on 01/01/2026. Do not invent a rate for a new teacher.
        return BILLING_UNIT_AMOUNT if date and date < fields.Date.to_date('2026-01-01') else 0.0

    def _schedule_label(self):
        self.ensure_one()
        title = {'mr': 'Thầy', 'ms': 'Cô'}.get(self.teaching_title, 'GV')
        return '%s %s' % (title, self.name)

    @api.constrains('meeting_url')
    def _check_meeting_url(self):
        for teacher in self:
            if not teacher.meeting_url:
                continue
            try:
                url = urlsplit(teacher.meeting_url)
                valid = (url.scheme in ('https', 'http') and url.hostname
                         and not url.username and not url.password
                         and not any(c.isspace() for c in teacher.meeting_url))
            except ValueError:
                valid = False
            if not valid:
                raise ValidationError('Link học phải là URL đầy đủ bắt đầu bằng https:// hoặc http://.')

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            vals['schedule_edit_token'] = secrets.token_urlsafe(32)
            vals['name'] = normalize_name(vals.get('name'))
            if vals.get('meeting_url'):
                vals['meeting_url'] = vals['meeting_url'].strip()
        return super().create(vals_list)

    def write(self, vals):
        if vals.get('meeting_url'):
            vals['meeting_url'] = vals['meeting_url'].strip()
        if vals.get('name'):
            vals['name'] = normalize_name(vals['name'])
        return super().write(vals)

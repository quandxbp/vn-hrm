# -*- coding: utf-8 -*-
import math

from odoo import api, fields, models
from odoo.exceptions import UserError, ValidationError


class EduTeacherRate(models.Model):
    _name = 'edu.teacher.rate'
    _inherit = ['edu.currency.mixin']
    _description = 'Lịch sử đơn giá giáo viên'
    _order = 'teacher_id, date_from desc'

    teacher_id = fields.Many2one(
        'edu.teacher', 'Giáo viên', required=True, ondelete='cascade', index=True)
    date_from = fields.Date('Ngày hiệu lực', required=True)
    rate = fields.Monetary('Giá 1:1 (mỗi 1,0)', required=True)
    rate_pair = fields.Monetary('Giá 1:2 (mỗi 1,0)', required=True)
    rate_testing = fields.Monetary('Giá Speaking Test (mỗi 1,0)', required=True,
        help='Đơn giá riêng cho Speaking Test. Ban đầu lấy bằng giá 1:2, sau đó có thể chỉnh độc lập.')
    note = fields.Char('Ghi chú')

    _sql_constraints = [
        ('teacher_date_uniq', 'unique(teacher_id, date_from)',
         'Giáo viên đã có đơn giá tại ngày hiệu lực này.'),
        ('rate_positive', 'check(rate >= 0)', 'Đơn giá không được âm.'),
        ('rate_pair_positive', 'check(rate_pair >= 0)', 'Đơn giá 1:2 không được âm.'),
        ('rate_testing_positive', 'check(rate_testing >= 0)', 'Đơn giá Speaking Test không được âm.'),
    ]

    @api.constrains('rate', 'rate_pair', 'rate_testing')
    def _check_finite_rates(self):
        if any(not math.isfinite(value) or value < 0 for rec in self for value in (rec.rate, rec.rate_pair, rec.rate_testing)):
            raise ValidationError('Đơn giá giáo viên phải là số không âm, hữu hạn.')

    @api.model
    def _validate_rate_values(self, vals):
        for name in ('rate', 'rate_pair', 'rate_testing'):
            if name in vals:
                try:
                    value = float(vals[name] or 0)
                except (TypeError, ValueError):
                    raise ValidationError('Đơn giá giáo viên phải là số không âm, hữu hạn.')
                if not math.isfinite(value) or value < 0:
                    raise ValidationError('Đơn giá giáo viên phải là số không âm, hữu hạn.')

    def _check_not_paid(self):
        """Không sửa hoặc xoá đơn giá đã dùng tính lương cho buổi đã trả lương."""
        for rate in self:
            used = self.env['edu.session'].sudo().search_count([
                ('teacher_id', '=', rate.teacher_id.id), ('date', '>=', rate.date_from),
                ('paid', '=', True)])
            if used:
                raise UserError(
                    'Giáo viên %s đã có buổi đã trả lương từ %s, không sửa hoặc xoá đơn giá này. '
                    'Hãy thêm một dòng đơn giá mới.' % (rate.teacher_id.name, rate.date_from))

    @api.model
    def _check_month_open(self, dates):
        """Không thêm, sửa, xoá đơn giá có ngày hiệu lực nằm trong tháng đã chốt lương."""
        Period = self.env['edu.payroll.period'].sudo()
        for date in filter(None, dates):
            if Period.search_count([
                    ('state', '=', 'locked'), ('date_from', '<=', date), ('date_to', '>=', date)]):
                raise UserError(
                    'Tháng của ngày %s đã chốt lương, không thêm, sửa hoặc xoá đơn giá có hiệu lực '
                    'trong tháng này. Hãy thêm đơn giá mới với ngày hiệu lực ở tháng chưa chốt.' % date)

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            # Older callers supplied one price for both class sizes.
            vals.setdefault('rate_pair', vals.get('rate', 0))
            vals.setdefault('rate_testing', vals['rate_pair'])
            self._validate_rate_values(vals)
        self._check_month_open([v.get('date_from') for v in vals_list])
        rates = super().create(vals_list)
        rates._recompute_sessions()
        return rates

    def write(self, vals):
        self._validate_rate_values(vals)
        if {'rate', 'rate_pair', 'rate_testing', 'date_from', 'teacher_id'} & set(vals):
            self._check_not_paid()
            self._check_month_open(self.mapped('date_from') + [vals.get('date_from')])
        old = [(r.teacher_id, r.date_from) for r in self]
        res = super().write(vals)
        for teacher, date_from in old:
            self.env['edu.session']._recompute_rates(teacher, date_from)
        self._recompute_sessions()
        return res

    def unlink(self):
        self._check_not_paid()
        self._check_month_open(self.mapped('date_from'))
        old = [(r.teacher_id, r.date_from) for r in self]
        res = super().unlink()
        for teacher, date_from in old:
            self.env['edu.session']._recompute_rates(teacher, date_from)
        return res

    def _recompute_sessions(self):
        for rate in self:
            self.env['edu.session']._recompute_rates(rate.teacher_id, rate.date_from)

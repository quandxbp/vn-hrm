import math

from odoo import api, fields, models
from odoo.exceptions import AccessError, ValidationError
from odoo.tools.float_utils import float_compare
from odoo.tools.sql import column_exists


class SessionBillingBaseline(models.Model):
    _inherit = 'edu.session'

    student_hours_base = fields.Float('Giờ học viên ban đầu', default=0.5, tracking=True)
    teacher_hours_base = fields.Float('Giờ giáo viên ban đầu', default=0.5, tracking=True)
    billing_baseline_origin = fields.Selection(
        [('planned', 'Theo kế hoạch ban đầu'), ('legacy', 'Lấy từ hệ số tại thời điểm chuyển đổi')],
        string='Nguồn hệ số ban đầu', default='planned', readonly=True, copy=False)
    billing_adjustment_reason = fields.Text('Lý do điều chỉnh', tracking=True, copy=False)
    student_hours_adjustment_reason = fields.Text('Lý do sửa Giờ học viên', tracking=True, copy=False)
    billing_adjusted = fields.Boolean('Đã điều chỉnh giờ', compute='_compute_billing_adjusted')

    def _auto_init(self):
        # Capture existing factors once, including zero and closed payroll periods.
        # SQL only populates NEW columns; it never recalculates or unlocks a lesson.
        new_columns = [name for name in ('student_hours_base', 'teacher_hours_base', 'billing_baseline_origin')
                       if not column_exists(self.env.cr, self._table, name)]
        new_student_reason = not column_exists(self.env.cr, self._table, 'student_hours_adjustment_reason')
        result = super()._auto_init()
        for name in new_columns:
            if name == 'billing_baseline_origin':
                self.env.cr.execute("UPDATE edu_session SET billing_baseline_origin = 'legacy'")
            else:
                actual = name.removesuffix('_base')
                self.env.cr.execute('UPDATE edu_session SET %s = %s' % (name, actual))
        if new_student_reason:
            self.env.cr.execute("""
                UPDATE edu_session
                   SET student_hours_adjustment_reason = billing_adjustment_reason
                 WHERE billing_adjustment_reason IS NOT NULL
                   AND round(student_hours::numeric, 4) <> round(student_hours_base::numeric, 4)
            """)
        return result

    @api.depends('student_hours', 'student_hours_base', 'teacher_hours', 'teacher_hours_base')
    def _compute_billing_adjusted(self):
        for session in self:
            session.billing_adjusted = any(
                float_compare(session[name], session[name + '_base'], precision_digits=4)
                for name in ('student_hours', 'teacher_hours'))

    @api.constrains('student_hours_base', 'teacher_hours_base')
    def _check_billing_baseline(self):
        for session in self:
            if any(not math.isfinite(session[name]) or session[name] < 0
                   for name in ('student_hours_base', 'teacher_hours_base')):
                raise ValidationError('Giờ ban đầu phải là số không âm.')

    @api.onchange('student_hours_base', 'teacher_hours_base')
    def _onchange_billing_baseline(self):
        if not self._origin.id:
            self.student_hours = self.student_hours_base
            self.teacher_hours = self.teacher_hours_base

    @api.onchange('student_hours', 'teacher_hours')
    def _onchange_initial_actual_hours(self):
        if not self._origin.id:
            self.student_hours_base = self.student_hours
            self.teacher_hours_base = self.teacher_hours

    @api.model_create_multi
    def create(self, vals_list):
        defaults = self.default_get(['student_hours', 'teacher_hours',
                                     'student_hours_base', 'teacher_hours_base'])
        prepared = []
        for incoming in vals_list:
            vals = dict(incoming)
            for name in ('student_hours', 'teacher_hours'):
                base = name + '_base'
                if base not in vals:
                    vals[base] = vals.get(name, self.env.context.get(
                        'default_' + name, defaults.get(base, defaults.get(name, 0.5))))
                vals.setdefault(name, vals[base])
            if vals.get('billing_adjustment_reason') and float_compare(
                    vals['student_hours'], vals['student_hours_base'], precision_digits=4):
                vals.setdefault('student_hours_adjustment_reason', vals['billing_adjustment_reason'])
            # A client cannot mark a newly created lesson as migrated legacy data.
            vals['billing_baseline_origin'] = 'planned'
            prepared.append(vals)
        return super().create(prepared)

    def write(self, vals):
        if 'billing_baseline_origin' in vals:
            raise AccessError('Nguồn hệ số ban đầu không được chỉnh sửa.')
        changed = {
            name for name in ('student_hours', 'teacher_hours', 'student_hours_base', 'teacher_hours_base')
            if name in vals and any(float_compare(session[name], vals[name], precision_digits=4) for session in self)
        }
        if changed & {'student_hours_base', 'teacher_hours_base'} and not self.env.user.has_group(
                'edu_gvnn.group_edu_manager'):
            raise AccessError('Chỉ Quản lý được sửa giờ ban đầu.')
        if changed & {'student_hours', 'student_hours_base'}:
            # Older integrations sent the shared reason for either type of adjustment.
            if 'student_hours_adjustment_reason' not in vals and vals.get('billing_adjustment_reason'):
                vals = dict(vals, student_hours_adjustment_reason=vals['billing_adjustment_reason'])
        return super().write(vals)

    def copy_data(self, default=None):
        self.ensure_one()
        values = {
            'student_hours': self.student_hours_base,
            'teacher_hours': self.teacher_hours_base,
            'billing_adjustment_reason': False,
            'student_hours_adjustment_reason': False,
            **(default or {}),
        }
        return super().copy_data(values)

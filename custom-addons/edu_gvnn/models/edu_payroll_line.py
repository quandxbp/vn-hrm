# -*- coding: utf-8 -*-
from collections import defaultdict

from markupsafe import Markup
from odoo import api, fields, models
from odoo.tools.misc import formatLang


class EduPayrollLine(models.Model):
    _name = 'edu.payroll.line'
    _inherit = ['edu.currency.mixin']
    _description = 'Chi tiết lương giáo viên theo kỳ'
    _order = 'period_id, teacher_type, teacher_id'

    period_id = fields.Many2one('edu.payroll.period', 'Kỳ lương', required=True, ondelete='cascade', index=True)
    teacher_id = fields.Many2one('edu.teacher', 'Giáo viên', required=True, index=True)
    teacher_type = fields.Selection(related='teacher_id.teacher_type', store=True)
    agency_id = fields.Many2one(related='teacher_id.agency_id', store=True)
    session_count = fields.Integer('Số buổi')
    hours = fields.Float('Giờ tính cho giáo viên')
    rate_end_month = fields.Monetary('Đơn giá cuối tháng (mỗi hệ số)')
    amount = fields.Monetary('Lương nội bộ')
    warning_count = fields.Integer('Buổi có cảnh báo')
    session_ids = fields.Many2many('edu.session', compute='_compute_teaching_details', string='Các buổi trong kỳ')
    month_summary = fields.Html('Tổng trong tháng', compute='_compute_teaching_details')
    daily_summary = fields.Html('Tổng theo ngày', compute='_compute_teaching_details')
    weekly_summary = fields.Html('Tổng theo tuần', compute='_compute_teaching_details')
    agency_hours = fields.Float('Giờ tính tiền Agency')
    agency_amount = fields.Monetary('Lương Agency')
    diff_hours = fields.Float('Lệch giờ tính tiền', compute='_compute_diff', store=True)
    diff_amount = fields.Monetary('Lệch lương', compute='_compute_diff', store=True)
    status = fields.Selection(
        [('no_session', 'Không có buổi dạy'), ('no_rate', 'Chưa có đơn giá'),
         ('warning', 'Có cảnh báo'), ('agency_diff', 'Lệch Agency'), ('ok', 'OK')],
        string='Trạng thái', compute='_compute_status', store=True)

    _sql_constraints = [
        ('period_teacher_uniq', 'unique(period_id, teacher_id)', 'Giáo viên đã có trong kỳ lương này.'),
    ]

    def action_view_teaching_details(self):
        self.ensure_one()
        self.check_access_rights('read')
        self.check_access_rule('read')
        return {
            'type': 'ir.actions.act_window',
            'name': 'Chi tiết theo giáo viên · %s' % self.teacher_id.display_name,
            'res_model': self._name,
            'res_id': self.id,
            'view_mode': 'form',
            'views': [(self.env.ref('edu_gvnn.view_edu_payroll_line_form').id, 'form')],
            'target': 'new',
            'context': dict(self.env.context, create=False, edit=False, delete=False,
                            form_view_initial_mode='readonly'),
        }

    def _teaching_summary_table(self, rows, total_sessions):
        """Use the same payable hours/amounts as payroll, including locked snapshots."""
        self.ensure_one()

        def row(label, sessions, total=False):
            paid = sessions.filtered(lambda session: session.paid_hours > 0)
            return Markup('<tr class="{}"><th scope="row">{}</th><td>{}</td><td>{}</td>'
                          '<td>{}</td><td>{} đ</td></tr>').format(
                'fw-bold table-light' if total else '', label, len(sessions), len(paid),
                formatLang(self.env, sum(paid.mapped('paid_hours')), digits=2),
                formatLang(self.env, sum(paid.mapped('teacher_amount')), digits=0))

        body = Markup('').join(row(label, sessions) for label, sessions in rows)
        return Markup(
            '<div class="table-responsive edu_payroll_summary_table"><table class="table table-sm">'
            '<thead><tr><th>{}</th><th>Số buổi theo lịch</th><th>Buổi tính lương</th>'
            '<th>Giờ tính lương</th><th>Thành tiền</th></tr></thead>'
            '<tbody>{}</tbody><tfoot>{}</tfoot></table></div>').format(
                'Thống kê', body, row('Tổng tháng', total_sessions, total=True))

    def _teaching_month_cards(self, sessions):
        self.ensure_one()
        paid = sessions.filtered(lambda session: session.paid_hours > 0)
        metrics = [
            ('Buổi theo lịch', str(len(sessions)), ''),
            ('Buổi tính lương', str(len(paid)), ''),
            ('Giờ tính lương', formatLang(self.env, sum(paid.mapped('paid_hours')), digits=2), ''),
            ('Tổng tiền tháng', formatLang(self.env, sum(paid.mapped('teacher_amount')), digits=0) + ' đ',
             'edu_payroll_metric_total'),
        ]
        return Markup('<div class="edu_payroll_metrics">{}</div>').format(Markup('').join(
            Markup('<div class="edu_payroll_metric {}"><span>{}</span><strong>{}</strong></div>').format(
                css, label, value) for label, value, css in metrics))

    @api.depends('teacher_id', 'period_id.date_from', 'period_id.date_to')
    def _compute_teaching_details(self):
        # Non-stored: opening the report reads current lessons without recomputing
        # or modifying payroll lines, attendance, rates or the month's lock.
        Session = self.env['edu.session']
        for line in self:
            sessions = Session.search([
                ('teacher_id', '=', line.teacher_id.id),
                ('date', '>=', line.period_id.date_from),
                ('date', '<=', line.period_id.date_to),
            ], order='date, time_start, id') if line.teacher_id and line.period_id.date_from else Session
            line.session_ids = sessions
            daily = defaultdict(lambda: Session)
            weekly = defaultdict(lambda: Session)
            for session in sessions:
                daily[session.date] |= session
                weekly[session.week_id] |= session
            line.month_summary = line._teaching_month_cards(sessions)
            line.daily_summary = line._teaching_summary_table(
                [(date.strftime('%d/%m/%Y'), daily[date]) for date in sorted(daily)], sessions)
            weeks = sorted(weekly, key=lambda week: (week.date_from or line.period_id.date_from, week.id or 0))
            line.weekly_summary = line._teaching_summary_table(
                [(week.display_name if week else 'Chưa có tuần', weekly[week]) for week in weeks], sessions)

    @api.depends('hours', 'amount', 'agency_hours', 'agency_amount')
    def _compute_diff(self):
        for rec in self:
            entered = bool(rec.agency_hours or rec.agency_amount)
            rec.diff_hours = rec.agency_hours - rec.hours if entered else 0.0
            rec.diff_amount = rec.agency_amount - rec.amount if entered else 0.0

    @api.depends('session_count', 'rate_end_month', 'warning_count', 'diff_hours', 'diff_amount',
                 'agency_hours', 'agency_amount')
    def _compute_status(self):
        for rec in self:
            if not rec.session_count:
                rec.status = 'no_session'
            elif not rec.rate_end_month:
                rec.status = 'no_rate'
            elif rec.warning_count:
                rec.status = 'warning'
            elif (rec.agency_hours or rec.agency_amount) and (
                    abs(rec.diff_hours) > 0.01 or abs(rec.diff_amount) > 1):
                rec.status = 'agency_diff'
            else:
                rec.status = 'ok'

# -*- coding: utf-8 -*-
from datetime import date

from odoo import api, fields, models, tools
from odoo.exceptions import ValidationError


class EduFinanceMonthHistory(models.Model):
    _name = 'edu.finance.month.history'
    _inherit = ['edu.currency.mixin']
    _description = 'Tổng hợp tài chính lịch sử'
    _rec_name = 'month'

    month = fields.Date('Tháng', required=True)
    coverage_through = fields.Date('Số liệu đến hết', required=True)
    revenue = fields.Monetary('Tiền đã học', required=True)
    salary = fields.Monetary('Lương GV', required=True)
    source_note = fields.Char('Nguồn và đối soát', required=True)

    _sql_constraints = [
        ('month_unique', 'unique(month)', 'Kỳ này đã có tổng hợp lịch sử.'),
    ]

    @api.constrains('month', 'coverage_through')
    def _check_coverage(self):
        for row in self:
            if row.month.day != 1 or row.coverage_through.replace(day=1) != row.month:
                raise ValidationError('Ngày chốt phải nằm trong tháng tổng hợp.')


class EduReportFinance(models.Model):
    """Thu, doanh thu ghi nhận, lương GV và chi phí khác gộp theo ngày, để làm báo cáo tài chính."""
    _name = 'edu.report.finance'
    _inherit = ['edu.currency.mixin']
    _description = 'Báo cáo tài chính'
    _auto = False
    _order = 'date desc'

    date = fields.Date('Ngày', readonly=True)
    source = fields.Selection(
        [('income', 'Phiếu thu học phí'), ('history', 'Thu học phí theo Excel'),
         ('refund', 'Phiếu hoàn học phí'), ('revenue', 'Doanh thu ghi nhận'),
         ('salary', 'Lương GV'), ('expense', 'Chi phí khác'),
         ('historical_operations', 'Tiền đã học và lương từ Excel')], string='Nguồn', readonly=True)
    coverage_through = fields.Date('Số liệu đến hết', readonly=True)
    source_note = fields.Char('Nguồn và đối soát', readonly=True)
    income = fields.Monetary('Thu học phí', readonly=True,
        help='Tổng khoản thu từ Excel và phiếu thu thuộc kỳ, trước khi trừ hoàn học phí.')
    refund = fields.Monetary('Hoàn học phí', readonly=True)
    revenue = fields.Monetary('Tiền đã học', readonly=True)
    salary = fields.Monetary('Lương GV', readonly=True)
    other_expense = fields.Monetary('Chi phí khác', readonly=True)
    total_cost = fields.Monetary('Tổng chi phí', readonly=True)
    after_salary = fields.Monetary('Lãi sau lương', readonly=True,
        help='Tiền đã học trừ lương giáo viên, trước chi phí khác.')
    cash_flow = fields.Monetary('Thu ròng sau chi phí', readonly=True,
        help='Thu học phí trừ hoàn học phí và chi phí ghi nhận trong kỳ.')
    profit = fields.Monetary('Lãi/lỗ ghi nhận', readonly=True,
        help='Tiền đã học trừ lương giáo viên và chi phí khác. Các tháng có tổng hợp lịch sử và thiếu chi phí khác được xem ở cột Lãi sau lương.')

    @api.model
    def _dashboard_period(self, year, month):
        today = fields.Date.context_today(self)
        year = today.year if year is False else year
        if type(year) is not int or not 1900 <= year <= 2100 or type(month) is not int or not 0 <= month <= 12:
            raise ValidationError('Chọn năm từ 1900 đến 2100 và tháng hợp lệ.')
        start = date(year, month or 1, 1)
        end = date(year, month + 1, 1) if 0 < month < 12 else date(year + 1, 1, 1)
        return start, end

    @api.model
    def get_finance_dashboard(self, year=False, month=0):
        self.check_access_rights('read')
        start, _ = self._dashboard_period(year, month)
        year = start.year
        year_start, year_end = date(year, 1, 1), date(year + 1, 1, 1)
        measures = ('income', 'refund', 'revenue', 'salary', 'other_expense', 'total_cost', 'after_salary', 'profit')
        groups = self._read_group([('date', '>=', year_start), ('date', '<', year_end)],
                                  ['date:month'], [f'{key}:sum' for key in measures])
        amounts = {key.month: dict(zip(measures, row)) for key, *row in groups}
        history = self.env['edu.finance.month.history'].search(
            [('month', '>=', year_start), ('month', '<', year_end)])
        historical_months = set(history.mapped(lambda row: row.month.month))
        rows = [dict({key: None for key in measures}, **amounts.get(number, {}),
                     month=number, has_data=number in amounts, historical=number in historical_months)
                for number in range(1, 13)]
        selected = [row for row in rows if row['has_data'] and (not month or row['month'] == month)]
        summary = {key: sum(row[key] or 0 for row in selected) for key in measures[:-2]}
        profit_values = [row['profit'] for row in selected if row['profit'] is not None]
        margin_values = [row['after_salary'] for row in selected if row['after_salary'] is not None]
        has_history = any(row['historical'] for row in selected)
        summary.update(historical=has_history, has_data=bool(selected),
                       profit=sum(profit_values) if profit_values and not has_history else None,
                       after_salary=sum(margin_values) if margin_values else None)
        years = {group[0].year for group in self._read_group([], ['date:year'])}
        years.update((fields.Date.context_today(self).year, year))
        return {'year': year, 'month': month, 'years': sorted(years, reverse=True),
                'period': '%02d/%s' % (month, year) if month else str(year),
                'currency_id': self.env.ref('base.VND').id, 'summary': summary, 'months': rows}

    @api.model
    def open_finance_dashboard_details(self, year=False, month=0, analysis=False):
        self.check_access_rights('read')
        start, end = self._dashboard_period(year, month)
        action = self.env['ir.actions.actions']._for_xml_id('edu_gvnn.action_edu_report_finance')
        views = [('pivot' if analysis else 'tree'), ('tree' if analysis else 'pivot'), 'graph']
        action.update(domain=[('date', '>=', str(start)), ('date', '<', str(end))], view_mode=','.join(views),
                      views=[(self.env.ref(f'edu_gvnn.view_edu_report_finance_{kind}').id, kind)
                             for kind in views], context={})
        return action

    def init(self):
        tools.drop_view_if_exists(self.env.cr, self._table)
        self.env.cr.execute("""
            CREATE OR REPLACE VIEW edu_report_finance AS (
                WITH historical_months AS (
                    SELECT * FROM edu_finance_month_history
                )
                SELECT row_number() OVER (ORDER BY src.source, src.source_id) AS id,
                       src.source, src.date, src.income, src.refund, src.revenue,
                       src.salary, src.other_expense, src.coverage_through, src.source_note,
                       src.salary + src.other_expense AS total_cost,
                       src.income - src.refund - src.salary - src.other_expense AS cash_flow,
                       CASE WHEN src.source IN ('revenue', 'salary', 'historical_operations')
                            THEN src.revenue - src.salary END AS after_salary,
                       CASE WHEN src.source IN ('revenue', 'salary', 'expense')
                                  AND historical_months.id IS NULL
                            THEN src.revenue - src.salary - src.other_expense END AS profit
                FROM (
                    SELECT CASE WHEN p.payment_type = 'refund' THEN 'refund' ELSE 'income' END AS source,
                           p.id AS source_id, p.date,
                           CASE WHEN p.payment_type = 'payment' THEN p.amount ELSE 0.0 END AS income,
                           CASE WHEN p.payment_type = 'refund' THEN -p.amount ELSE 0.0 END AS refund,
                           0.0 AS revenue, 0.0 AS salary, 0.0 AS other_expense,
                           NULL::date AS coverage_through, NULL::varchar AS source_note
                      FROM edu_tuition_payment p JOIN edu_student student ON student.id = p.student_id
                     WHERE (p.date >= student.opening_date OR
                            (student.opening_date IS NULL AND COALESCE(student.opening_balance, 0) = 0))
                       AND (p.payment_type = 'refund' OR NOT EXISTS (
                           SELECT FROM edu_tuition_collection_history h
                            WHERE h.student_id = p.student_id
                              AND h.month = date_trunc('month', p.date)::date
                              AND p.date <= h.coverage_through
                       ))
                    UNION ALL
                    SELECT 'history', h.id, h.month, h.amount, 0.0, 0.0, 0.0, 0.0, NULL, NULL
                      FROM edu_tuition_collection_history h
                    UNION ALL
                    SELECT 'historical_operations', h.id, h.month, 0.0, 0.0, h.revenue,
                           h.salary, 0.0, h.coverage_through, h.source_note
                      FROM historical_months h
                    UNION ALL
                    SELECT 'revenue', a.id, a.date, 0.0, 0.0, a.charge_amount, 0.0, 0.0, NULL, NULL
                      FROM edu_session_attendee a WHERE a.charge_amount <> 0
                       AND NOT EXISTS (SELECT FROM historical_months h WHERE a.date BETWEEN h.month AND h.coverage_through)
                    UNION ALL
                    SELECT 'salary', s.id, s.date, 0.0, 0.0, 0.0, s.teacher_amount, 0.0, NULL, NULL
                      FROM edu_session s WHERE s.teacher_amount <> 0
                       AND NOT EXISTS (SELECT FROM historical_months h WHERE s.date BETWEEN h.month AND h.coverage_through)
                    UNION ALL
                    SELECT 'expense', e.id, e.date, 0.0, 0.0, 0.0, 0.0, e.amount, NULL, NULL
                      FROM edu_other_expense e
                ) src
                LEFT JOIN historical_months ON historical_months.month = date_trunc('month', src.date)::date
            )""")

import base64
import calendar
import io
from collections import defaultdict
from datetime import date, timedelta

import xlsxwriter

from odoo import api, fields, models
from odoo.exceptions import AccessError, UserError, ValidationError


def month_start(value, offset=0):
    year, month = divmod(value.year * 12 + value.month - 1 + offset, 12)
    return date(year, month + 1, 1)


class PayrollDashboard(models.Model):
    _inherit = 'edu.payroll.period'

    @api.model
    def _salary_range(self, year=False, month=False):
        if not self.env.user.has_group('edu_gvnn.group_edu_manager'):
            raise AccessError('Chỉ Quản lý được xem thống kê lương giáo viên.')
        self.check_access_rights('read')
        today = fields.Date.context_today(self)
        year = today.year if year is False or year is None else year
        month = today.month if month is False or month is None else month
        if type(year) is not int or type(month) is not int or not 1900 <= year <= 2100 or not 1 <= month <= 12:
            raise ValidationError('Tháng/năm không hợp lệ.')
        start = date(year, month, 1)
        return start, min(today, date(year, month, calendar.monthrange(year, month)[1]))

    @api.model
    def _salary_summary(self, sessions):
        payable = sessions.filtered(lambda s: s.paid_hours > 0)
        return {'scheduled': len(sessions), 'count': len(payable),
                'hours': sum(payable.mapped('paid_hours')),
                'amount': sum(payable.mapped('teacher_amount')),
                'missing_rate': len(payable.filtered(lambda s: s.teacher_rate <= 0))}

    @api.model
    def _salary_buckets(self, sessions, kind, start, end):
        groups = defaultdict(lambda: self.env['edu.session'])
        for session in sessions:
            groups[session.date if kind == 'day' else session.week_id] |= session
        rows = []
        for key, records in groups.items():
            if kind == 'day':
                label, first, last = key.strftime('%d/%m/%Y'), key, key
            else:
                label = 'Tuần %s' % key.number if key else 'Chưa có tuần'
                first = max(start, key.date_from) if key else min(records.mapped('date'))
                last = min(end, key.date_to) if key else max(records.mapped('date'))
            rows.append({'label': label, 'date_from': first, 'date_to': last,
                         **self._salary_summary(records)})
        return sorted(rows, key=lambda row: (row['date_from'], row['label']))

    @api.model
    def _salary_data(self, year=False, month=False):
        start, end = self._salary_range(year, month)
        history_start = month_start(start, -5)
        history = self.env['edu.session'].search([
            ('date', '>=', history_start), ('date', '<=', end)], order='date,time_start,id')
        sessions = history.filtered(lambda s: s.date >= start)
        groups = defaultdict(lambda: self.env['edu.session'])
        for session in sessions:
            groups[session.teacher_id] |= session
        rows = [{'id': teacher.id, 'name': teacher.name, **self._salary_summary(records)}
                for teacher, records in groups.items()]
        rows.sort(key=lambda row: (-row['amount'], row['name']))
        trend = []
        for offset in range(-5, 1):
            first = month_start(start, offset)
            last = month_start(first, 1) - timedelta(days=1)
            trend.append({'label': first.strftime('%m/%Y'), 'year': first.year, 'month': first.month,
                          **self._salary_summary(history.filtered(lambda s: first <= s.date <= last))})
        period = self.search([('date_from', '=', start)], limit=1)
        weekly = self._salary_buckets(sessions, 'week', start, end)
        for row in weekly:
            row['range'] = '%s–%s' % (row['date_from'].strftime('%d/%m'), row['date_to'].strftime('%d/%m'))
            row['date_from'], row['date_to'] = str(row['date_from']), str(row['date_to'])
        latest = sessions.filtered(lambda s: s.paid_hours > 0)
        result = {'year': start.year, 'month': start.month, 'month_label': start.strftime('%m/%Y'),
                  'date_from': str(start), 'date_to': str(end),
                  'range_label': '%s → %s' % (start.strftime('%d/%m/%Y'), end.strftime('%d/%m/%Y')) if end >= start else 'Chưa đến kỳ',
                  'future': end < start, 'currency_id': self.env.ref('base.VND').id,
                  'period_id': period.id or False, 'period_state': period.state or False,
                  'summary': {**self._salary_summary(sessions),
                              'teachers': sum(row['count'] > 0 for row in rows)},
                  'teachers': rows, 'trend': trend, 'weekly': weekly,
                  'latest_lesson': max(latest.mapped('date')).strftime('%d/%m/%Y') if latest else False}
        return result, sessions

    @api.model
    def get_salary_dashboard(self, year=False, month=False):
        return self._salary_data(year, month)[0]

    @api.model
    def open_salary_sessions(self, year, month, missing_rate=False):
        start, end = self._salary_range(year, month)
        action = self.env['ir.actions.actions']._for_xml_id('edu_gvnn.action_edu_session')
        action['name'] = 'Buổi tính lương · %s' % start.strftime('%m/%Y')
        action['domain'] = [('date', '>=', start), ('date', '<=', end), ('paid_hours', '>', 0)]
        if missing_rate:
            action['domain'].append(('teacher_rate', '<=', 0))
        action['context'] = dict(self.env.context, search_default_group_teacher=1)
        return action

    @api.model
    def open_salary_teacher(self, year, month, teacher_id):
        start, end = self._salary_range(year, month)
        teacher = self.env['edu.teacher'].browse(teacher_id).exists()
        if not teacher:
            raise UserError('Không tìm thấy giáo viên.')
        teacher.check_access_rule('read')
        sessions = self.env['edu.session'].search([
            ('teacher_id', '=', teacher.id), ('date', '>=', start), ('date', '<=', end)], order='date,time_start,id')
        if not sessions:
            raise UserError('Giáo viên chưa có buổi học trong khoảng đang xem.')
        summary = self._salary_summary(sessions)
        buckets = []
        for kind in ['day', 'week']:
            buckets += [fields.Command.create(dict(row, kind=kind)) for row in self._salary_buckets(sessions, kind, start, end)]
        detail = self.env['edu.payroll.stats.detail'].create({
            'teacher_id': teacher.id, 'date_from': start, 'date_to': end,
            'session_ids': [fields.Command.set(sessions.ids)], 'bucket_ids': buckets,
            'scheduled': summary['scheduled'], 'count': summary['count'],
            'hours': summary['hours'], 'amount': summary['amount']})
        return {'type': 'ir.actions.act_window', 'name': '%s · %s' % (teacher.name, start.strftime('%m/%Y')),
                'res_model': detail._name, 'res_id': detail.id, 'view_mode': 'form',
                'views': [(self.env.ref('edu_gvnn.view_payroll_stats_detail').id, 'form')],
                'target': 'new', 'context': dict(self.env.context, create=False, edit=False, delete=False)}

    @api.model
    def export_salary_dashboard(self, year, month):
        data, sessions = self._salary_data(year, month)
        stream = io.BytesIO()
        book = xlsxwriter.Workbook(stream, {'in_memory': True, 'strings_to_formulas': False, 'strings_to_urls': False})
        money = book.add_format({'num_format': '#,##0" ₫";[Red](#,##0" ₫")'})
        hours = book.add_format({'num_format': '0.00'})
        day = book.add_format({'num_format': 'dd/mm/yyyy'})
        head = book.add_format({'bold': True, 'bg_color': '#24436B', 'font_color': '#FFFFFF'})
        sheet = book.add_worksheet('Theo giáo viên')
        sheet.write(0, 0, 'LƯƠNG GIÁO VIÊN · %s' % data['month_label'])
        sheet.write(1, 0, data['range_label'] + ' · Lương phát sinh, chưa phải tiền đã thanh toán; không gồm Agency.')
        sheet.write_row(3, 0, ['Giáo viên', 'Buổi theo lịch', 'Buổi tính lương', 'Giờ tính lương', 'Tiền phát sinh', 'Buổi thiếu đơn giá'], head)
        for index, row in enumerate(data['teachers'], 4):
            sheet.write_string(index, 0, row['name'])
            sheet.write_number(index, 1, row['scheduled'])
            sheet.write_number(index, 2, row['count'])
            sheet.write_number(index, 3, row['hours'], hours)
            sheet.write_number(index, 4, row['amount'], money)
            sheet.write_number(index, 5, row['missing_rate'])
        index = len(data['teachers']) + 4
        sheet.write(index, 0, 'Tổng', head)
        for column, key in [(1, 'scheduled'), (2, 'count'), (3, 'hours'), (4, 'amount'), (5, 'missing_rate')]:
            sheet.write_number(index, column, data['summary'][key], money if key == 'amount' else hours if key == 'hours' else None)
        sheet.set_column(0, 0, 28)
        sheet.set_column(1, 5, 20)
        sheet.freeze_panes(4, 1)
        detail_sheet = book.add_worksheet('Các tiết dạy')
        detail_sheet.write_row(0, 0, ['Ngày', 'Giáo viên', 'Trạng thái', 'Loại lớp', 'Giờ tính lương', 'Đơn giá / 1,0', 'Thành tiền', 'Vẫn trả khi HV nghỉ'], head)
        states = dict(self.env['edu.session']._fields['state']._description_selection(self.env))
        types = dict(self.env['edu.session']._fields['teacher_rate_type']._description_selection(self.env))
        for index, session in enumerate(sessions, 1):
            detail_sheet.write_datetime(index, 0, session.date, day)
            detail_sheet.write_string(index, 1, session.teacher_id.name)
            detail_sheet.write_string(index, 2, states.get(session.state, ''))
            detail_sheet.write_string(index, 3, types.get(session.teacher_rate_type, ''))
            detail_sheet.write_number(index, 4, session.paid_hours, hours)
            detail_sheet.write_number(index, 5, session.teacher_rate, money)
            detail_sheet.write_number(index, 6, session.teacher_amount if session.paid_hours > 0 else 0, money)
            detail_sheet.write_string(index, 7, 'Có' if session.pay_teacher_when_absent else '')
        detail_sheet.set_column(0, 0, 14)
        detail_sheet.set_column(1, 1, 28)
        detail_sheet.set_column(2, 7, 22)
        detail_sheet.freeze_panes(1, 2)
        book.close()
        report = self.env['edu.payroll.stats.detail'].create({
            'date_from': data['date_from'], 'date_to': data['date_to'],
            'export_file': base64.b64encode(stream.getvalue()),
            'export_filename': 'Luong-giao-vien-%04d-%02d.xlsx' % (data['year'], data['month'])})
        return {'type': 'ir.actions.act_url', 'target': 'self',
                'url': '/web/content/%s/%s/export_file/%s?download=true' % (report._name, report.id, report.export_filename)}


class PayrollStatsDetail(models.TransientModel):
    _name = 'edu.payroll.stats.detail'
    _inherit = ['edu.currency.mixin']
    _description = 'Chi tiết thống kê lương giáo viên'

    teacher_id = fields.Many2one('edu.teacher', string='Giáo viên', readonly=True)
    date_from = fields.Date('Từ ngày', readonly=True)
    date_to = fields.Date('Đến ngày', readonly=True)
    scheduled = fields.Integer('Buổi theo lịch', readonly=True)
    count = fields.Integer('Buổi tính lương', readonly=True)
    hours = fields.Float('Giờ tính lương', readonly=True)
    amount = fields.Monetary('Tiền phát sinh', readonly=True)
    session_ids = fields.Many2many('edu.session', string='Các tiết dạy', readonly=True)
    bucket_ids = fields.One2many('edu.payroll.stats.bucket', 'detail_id', readonly=True)
    day_ids = fields.One2many('edu.payroll.stats.bucket', 'detail_id', domain=[('kind', '=', 'day')], readonly=True)
    week_ids = fields.One2many('edu.payroll.stats.bucket', 'detail_id', domain=[('kind', '=', 'week')], readonly=True)
    export_file = fields.Binary(attachment=False, readonly=True)
    export_filename = fields.Char(readonly=True)


class PayrollStatsBucket(models.TransientModel):
    _name = 'edu.payroll.stats.bucket'
    _inherit = ['edu.currency.mixin']
    _description = 'Tổng lương theo ngày/tuần'
    _order = 'date_from,id'

    detail_id = fields.Many2one('edu.payroll.stats.detail', required=True, ondelete='cascade')
    kind = fields.Selection([('day', 'Ngày'), ('week', 'Tuần')], required=True)
    label = fields.Char('Thống kê', readonly=True)
    date_from = fields.Date('Từ ngày', readonly=True)
    date_to = fields.Date('Đến ngày', readonly=True)
    scheduled = fields.Integer('Buổi theo lịch', readonly=True)
    count = fields.Integer('Buổi tính lương', readonly=True)
    hours = fields.Float('Giờ tính lương', readonly=True)
    amount = fields.Monetary('Tiền phát sinh', readonly=True)
    missing_rate = fields.Integer('Buổi thiếu đơn giá', readonly=True)

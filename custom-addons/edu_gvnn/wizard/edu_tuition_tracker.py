import base64
import calendar
import io
import json
from collections import defaultdict
from datetime import date

import xlsxwriter

from odoo import api, fields, models
from odoo.exceptions import AccessError, UserError, ValidationError
from ..tools import get_param

MONTHS = [(str(month), 'Tháng %s' % month) for month in range(1, 13)]
MONEY = ['opening_amount', 'received_amount', 'refund_amount', 'learned_amount', 'closing_amount', 'rounding_adjustment']


class TuitionTracker(models.TransientModel):
    _name = 'edu.tuition.tracker'
    _inherit = ['edu.currency.mixin']
    _description = 'Theo dõi học phí'

    year = fields.Integer('Năm', required=True, default=lambda self: fields.Date.context_today(self).year)
    display_mode = fields.Selection([('month', 'Theo tháng'), ('year', 'Tổng hợp năm')],
                                    default='month', required=True, readonly=True)
    month = fields.Selection(MONTHS, string='Tháng', required=True,
                             default=lambda self: str(fields.Date.context_today(self).month))
    student_state = fields.Selection([('studying', 'Đang học'), ('stopped', 'Ngưng học'), ('all', 'Tất cả')],
                                     string='Học viên', default='studying', required=True)
    warning_filter = fields.Selection([('all', 'Tất cả'), ('out', 'Hết học phí'), ('low', 'Gần hết học phí')],
                                      string='Cảnh báo', default='all', required=True)
    student_ids = fields.Many2many('edu.student', string='Chọn học viên')
    line_ids = fields.One2many('edu.tuition.tracker.line', 'tracker_id', string='Theo dõi học phí', readonly=True)
    year_line_ids = fields.One2many('edu.tuition.tracker.line', 'tracker_id', string='Tổng hợp năm', readonly=True)
    period_label = fields.Char(compute='_compute_needs_refresh')
    as_of_date = fields.Date('Tính đến ngày', readonly=True)
    generated_key = fields.Char(readonly=True)
    generated_at = fields.Datetime('Cập nhật lúc', readonly=True)
    needs_refresh = fields.Boolean(compute='_compute_needs_refresh')
    month_number = fields.Integer(compute='_compute_needs_refresh')
    covered_count = fields.Integer('Có dữ liệu', readonly=True)
    collection_count = fields.Integer('Có dữ liệu thu', readonly=True)
    student_count = fields.Integer('Học viên', readonly=True)
    received_amount = fields.Monetary('Tổng thu trong kỳ', readonly=True)
    learned_amount = fields.Monetary('Tiền đã học trong kỳ', readonly=True)
    refund_amount = fields.Monetary('Đã hoàn trong kỳ', readonly=True)
    closing_amount = fields.Monetary('Tổng số dư cuối kỳ', readonly=True)
    export_file = fields.Binary(attachment=False, readonly=True)
    export_filename = fields.Char(readonly=True)

    @api.constrains('year')
    def _check_year(self):
        if any(not 1900 <= report.year <= 2100 for report in self):
            raise ValidationError('Năm phải từ 1900 đến 2100.')

    def _filter_key(self):
        return json.dumps([self.display_mode, self.year, self.month, self.student_state, self.warning_filter, sorted(self.student_ids.ids), str(self.as_of_date or '')])

    @api.depends('display_mode', 'year', 'month', 'student_state', 'warning_filter', 'student_ids', 'generated_key', 'as_of_date')
    def _compute_needs_refresh(self):
        for report in self:
            report.month_number = int(report.month or 0)
            report.period_label = ('Tháng %02d/%s' % (report.month_number, report.year)
                                   if report.display_mode == 'month' else 'Năm %s' % report.year)
            report.needs_refresh = report.generated_key != report._filter_key()
            if report.as_of_date:
                report.period_label += ' · đến %s' % report.as_of_date.strftime('%d/%m/%Y')

    def _check_ready(self):
        self.ensure_one()
        self.check_access_rights('read')
        self.check_access_rule('read')
        self._check_owner()
        if self.needs_refresh:
            raise UserError('Bộ lọc đã thay đổi. Hãy cập nhật lại bảng trước.')

    def _check_owner(self):
        if not self.env.su and any(report.create_uid != self.env.user for report in self):
            raise AccessError('Hãy mở bảng Theo dõi học phí riêng của bạn từ menu Tài chính.')

    @api.model
    def action_open_report(self):
        report = self.create({})
        report.action_refresh()
        return report._view_action()

    def _view_action(self):
        self.ensure_one()
        return {'type': 'ir.actions.act_window', 'name': 'Theo dõi học phí', 'res_model': self._name,
                'res_id': self.id, 'view_mode': 'form', 'target': 'main',
                'views': [(self.env.ref('edu_gvnn.view_edu_tuition_tracker_form').id, 'form')],
                'context': dict(self.env.context, form_view_initial_mode='edit')}

    def action_open_year(self):
        self._check_ready()
        report = self.create({'display_mode': 'year', 'year': self.year, 'month': '12',
            'student_state': self.student_state, 'warning_filter': self.warning_filter,
            'student_ids': [fields.Command.set(self.student_ids.ids)]})
        report.action_refresh()
        return report._view_action()

    def action_open_month(self):
        self._check_ready()
        today = fields.Date.context_today(self)
        month = today.month if self.year == today.year else int(self.month)
        report = self.create({'display_mode': 'month', 'year': self.year, 'month': str(month),
            'student_state': self.student_state, 'warning_filter': self.warning_filter,
            'student_ids': [fields.Command.set(self.student_ids.ids)]})
        report.action_refresh()
        return report._view_action()

    def _collection_history(self, students, start, end):
        domain = [('month', '>=', start), ('coverage_through', '<=', end)]
        if self.student_state == 'all' and not self.student_ids:
            domain += ['|', ('student_id', 'in', students.ids), ('student_id', '=', False)]
        else:
            domain.append(('student_id', 'in', students.ids))
        linked, unlinked = defaultdict(list), defaultdict(list)
        for entry in self.env['edu.tuition.collection.history'].search(domain):
            if entry.student_id:
                linked[entry.student_id.id].append(entry)
            else:
                unlinked[entry.source_student_code].append(entry)
        return linked, unlinked

    def _apply_collections(self, values, payments, history):
        covered_through = {}
        for entry in history:
            month = entry.month.month
            covered_through[month] = max(covered_through.get(month, entry.coverage_through), entry.coverage_through)
            values['month_%02d' % month] += entry.amount
        for payment in payments:
            month = payment.date.month
            if payment.payment_type == 'payment' and (month not in covered_through or payment.date > covered_through[month]):
                values['month_%02d' % month] += payment.amount
        values['received_amount'] = self.env.ref('base.VND').round(sum(values['month_%02d' % m] for m in range(1, 13)))
        if history:
            values['history_ids'] = [fields.Command.set([entry.id for entry in history])]
            values['has_history'] = True

    def _prepare_lines(self, include_history=True):
        self.ensure_one()
        month = int(self.month)
        start = date(self.year, month if self.display_mode == 'month' else 1, 1)
        end = date(self.year, month, calendar.monthrange(self.year, month)[1])
        if self.as_of_date:
            end = min(end, self.as_of_date)
        domain = [('id', 'in', self.student_ids.ids)] if self.student_ids else []
        if self.student_state != 'all':
            domain.append(('state', '=', self.student_state))
        students = self.env['edu.student'].with_context(active_test=False).search(domain, order='code,id')
        linked, unlinked = self._collection_history(students, start, end) if include_history else ({}, {})
        payments = defaultdict(list)
        attendance = defaultdict(list)
        for payment in self.env['edu.tuition.payment'].search([('student_id', 'in', students.ids), ('date', '<=', end)]):
            payments[payment.student_id.id].append(payment)
        for attendee in self.env['edu.session.attendee'].search([('student_id', 'in', students.ids), ('date', '<=', end)]):
            attendance[attendee.student_id.id].append(attendee)
        currency = self.env.ref('base.VND')
        low = get_param(self.env, 'fee_low_threshold', 300000)
        lines = []
        blank_amounts = dict.fromkeys(MONEY + ['month_%02d' % m for m in range(1, 13)], 0)
        for student in students:
            ps, ats = payments[student.id], attendance[student.id]
            first = min([p.date for p in ps] + [a.date for a in ats], default=False)
            coverage = student.opening_date or (first if not student.opening_balance else False)
            valid = bool(coverage and coverage <= end and start <= end)
            effective_start = max(start, coverage) if valid else False
            values = {'student_id': student.id, 'coverage_start': effective_start,
                      'coverage_month': effective_start.month if valid else 13, 'has_period_data': valid}
            values.update(blank_amounts)
            current_payments = []
            if valid:
                ps = [p for p in ps if p.date >= coverage]
                ats = [a for a in ats if a.date >= coverage and a.present
                       and a.session_state == 'done' and a.session_type == 'lesson']
                opening = student.opening_balance + sum(p.amount for p in ps if p.date < start) - sum(
                    a.charge_amount for a in ats if a.date < start)
                current_payments = [p for p in ps if p.date >= effective_start]
                current_attendance = [a for a in ats if a.date >= effective_start]
                values['payment_ids'] = [fields.Command.set([p.id for p in current_payments])]
                values['attendance_ids'] = [fields.Command.set([a.id for a in current_attendance])]
                received = sum(p.amount for p in current_payments if p.payment_type == 'payment')
                refund = -sum(p.amount for p in current_payments if p.payment_type == 'refund')
                learned = sum(a.charge_amount for a in current_attendance)
                raw_close = opening + received - refund - learned
                values.update({key: currency.round(value) for key, value in {
                    'opening_amount': opening, 'received_amount': received, 'refund_amount': refund,
                    'learned_amount': learned, 'closing_amount': raw_close}.items()})
                values['rounding_adjustment'] = values['closing_amount'] - (
                    values['opening_amount'] + values['received_amount'] - values['refund_amount'] - values['learned_amount'])
                values['fee_warning'] = False if student.state != 'studying' else (
                    'out' if raw_close <= 0 else 'low' if raw_close < low else False)
                values['data_note'] = 'Thu gộp Excel; ngày thu quy ước' if any(
                    (p.import_key or '').startswith('excel-tonghop-opening-') for p in current_payments) else ''
            else:
                values['fee_warning'] = False
                values['data_note'] = 'Cần bổ sung ngày đầu kỳ' if student.opening_balance and not student.opening_date else 'Chưa có dữ liệu trong kỳ'
            history = linked.get(student.id, [])
            self._apply_collections(values, current_payments, history)
            if history:
                values['data_note'] = 'Có thu theo Excel; số dư tính từ ngày đầu kỳ' if valid else 'Có thu theo Excel; chưa có số dư cho kỳ này'
            if self.warning_filter == 'all' or values['fee_warning'] == self.warning_filter:
                lines.append(values)
        if self.warning_filter == 'all':
            for history in unlinked.values():
                values = dict(blank_amounts, coverage_month=13, payment_button=False,
                              data_note='Thu theo Excel, chưa liên kết hồ sơ học viên')
                self._apply_collections(values, (), history)
                lines.append(values)
        return lines

    def action_refresh(self):
        self.ensure_one()
        self.check_access_rights('write')
        self.check_access_rule('write')
        self._check_owner()
        self._check_year()
        values = self._prepare_lines(include_history=not self.as_of_date)
        self.line_ids.unlink()
        self.env['edu.tuition.tracker.line'].create([dict(v, tracker_id=self.id) for v in values])
        self.write({'generated_key': self._filter_key(), 'generated_at': fields.Datetime.now(),
                    'student_count': len(values), 'covered_count': sum(bool(v.get('has_period_data')) for v in values),
                    'collection_count': sum(bool(v.get('has_period_data') or v.get('has_history')) for v in values),
                    **{name: sum(v[name] for v in values) for name in (
                        'received_amount', 'refund_amount', 'learned_amount', 'closing_amount')},
                    'export_file': False, 'export_filename': False})
        return self._view_action()

    def action_export(self):
        self._check_ready()
        stream = io.BytesIO()
        workbook = xlsxwriter.Workbook(stream, {'in_memory': True})
        sheet = workbook.add_worksheet('Theo dõi học phí')
        title = workbook.add_format({'bold': True, 'font_size': 14})
        header = workbook.add_format({'bold': True, 'bg_color': '#24436B', 'font_color': 'white'})
        money = workbook.add_format({'num_format': '#,##0" ₫";[Red](#,##0" ₫")'})
        day = workbook.add_format({'num_format': 'dd/mm/yyyy'})
        months = int(self.month) if self.display_mode == 'year' else 0
        columns = ['Mã HV', 'Học viên', 'Ngày đầu kỳ', 'Số dư đầu kỳ'] + ['Tháng %s' % m for m in range(1, months+1)] + [
            'Tổng thu trong kỳ', 'Đã hoàn', 'Tiền đã học', 'Chênh làm tròn', 'Số dư cuối kỳ', 'Hiện trạng', 'Cảnh báo', 'Ghi chú']
        sheet.write(0, 0, 'THEO DÕI HỌC PHÍ — %s' % self.period_label.upper(), title)
        sheet.write(1, 0, 'Tổng thu gồm số liệu Excel và phiếu thu sau ngày chốt. Số dư chỉ tính từ ngày đầu kỳ trên từng dòng.')
        sheet.write_row(3, 0, columns, header)
        states = dict(self.env['edu.student']._fields['state']._description_selection(self.env))
        warnings = dict(self.env['edu.tuition.tracker.line']._fields['fee_warning']._description_selection(self.env))
        sum_columns = [3] + list(range(4, 4+months+5))
        for row_index, line in enumerate(self.line_ids, 4):
            sheet.write(row_index, 0, line.student_code)
            sheet.write(row_index, 1, line.student_name)
            if line.coverage_start:
                sheet.write_datetime(row_index, 2, line.coverage_start, day)
            if line.has_period_data:
                sheet.write_number(row_index, 3, line.opening_amount, money)
                for offset, name in enumerate(['refund_amount', 'learned_amount', 'rounding_adjustment', 'closing_amount'], 5+months):
                    sheet.write_number(row_index, offset, line[name], money)
            if line.has_period_data or line.has_history:
                sheet.write_number(row_index, 4+months, line.received_amount, money)
                for m in range(1, months+1):
                    amount = line['month_%02d' % m]
                    if amount or m >= line.coverage_month:
                        sheet.write_number(row_index, 3+m, amount, money)
            sheet.write_row(row_index, 9+months, [states.get(line.student_state, ''),
                warnings.get(line.fee_warning, ''), line.data_note or ''])
        total_row = 4 + len(self.line_ids)
        sheet.write(total_row, 1, 'Tổng', header)
        if self.line_ids:
            keys = ['opening_amount'] + ['month_%02d' % m for m in range(1, months+1)] + [
                'received_amount', 'refund_amount', 'learned_amount', 'rounding_adjustment', 'closing_amount']
            for col, name in zip(sum_columns, keys):
                letter = xlsxwriter.utility.xl_col_to_name(col)
                sheet.write_formula(total_row, col, '=SUM(%s5:%s%s)' % (letter, letter, total_row), money,
                                    sum(self.line_ids.mapped(name)))
        sheet.set_column(0, 0, 12)
        sheet.set_column(1, 1, 28)
        sheet.set_column(2, 2, 15)
        sheet.set_column(3, len(columns)-4, 18)
        sheet.set_column(len(columns)-3, len(columns)-2, 18)
        sheet.set_column(len(columns)-1, len(columns)-1, 42)
        sheet.freeze_panes(4, 2)
        if self.line_ids:
            sheet.autofilter(3, 0, total_row-1, len(columns)-1)
        sheet.hide_gridlines(2)
        sheet.set_landscape()
        sheet.fit_to_pages(1, 0)
        sheet.repeat_rows(3)
        workbook.close()
        self.write({'export_file': base64.b64encode(stream.getvalue()),
                    'export_filename': 'Theo-doi-hoc-phi-%s-%s.xlsx' % (self.year,
                        'nam' if self.display_mode == 'year' else self.month.zfill(2))})
        return {'type': 'ir.actions.act_url', 'url': '/web/content/%s/%s/export_file/%s?download=true' % (
            self._name, self.id, self.export_filename), 'target': 'self'}


    @api.model
    def _dashboard_report(self, scope='studying', student_id=False, persisted=False):
        self.check_access_rights('read')
        if scope not in ('studying', 'stopped', 'all'):
            raise ValidationError('Phạm vi học viên không hợp lệ.')
        today = fields.Date.context_today(self)
        values = {'year': today.year, 'month': str(today.month), 'display_mode': 'month',
                  'student_state': scope, 'warning_filter': 'all', 'as_of_date': today}
        if student_id:
            student = self.env['edu.student'].browse(student_id).exists()
            if not student:
                raise UserError('Không tìm thấy học viên.')
            student.check_access_rights('read')
            student.check_access_rule('read')
            values['student_ids'] = [fields.Command.set(student.ids)]
        return self.create(values) if persisted else self.new(values)

    @api.model
    def get_dashboard_data(self, scope='studying'):
        report = self._dashboard_report(scope)
        today = report.as_of_date
        values = report._prepare_lines(include_history=False)
        students = {s.id: s for s in self.env['edu.student'].browse([v['student_id'] for v in values])}
        counts = dict.fromkeys(['out', 'low', 'healthy', 'unknown', 'stopped'], 0)
        rows, payment_ids, attendance_ids = [], [], []
        for value in values:
            student = students[value['student_id']]
            status = ('unknown' if not value['has_period_data'] else 'stopped' if student.state != 'studying'
                      else value['fee_warning'] or 'healthy')
            counts[status] += 1
            rows.append({'id': student.id, 'name': student.name, 'code': student.code or '',
                         'status': status, 'balance': value['closing_amount'] if value['has_period_data'] else None,
                         'received': value['received_amount'], 'learned': value['learned_amount'],
                         'note': value.get('data_note') or ''})
            payment_ids.extend(value.get('payment_ids', [(6, 0, [])])[0][2])
            attendance_ids.extend(value.get('attendance_ids', [(6, 0, [])])[0][2])
        trend = {date(today.year, today.month, d): {'day': d, 'received': 0, 'learned': 0}
                 for d in range(1, today.day + 1)}
        for payment in self.env['edu.tuition.payment'].browse(payment_ids):
            if payment.date in trend and payment.payment_type == 'payment':
                trend[payment.date]['received'] += payment.amount
        for attendee in self.env['edu.session.attendee'].browse(attendance_ids):
            if attendee.date in trend:
                trend[attendee.date]['learned'] += attendee.charge_amount
        latest = self.env['edu.session.attendee'].search([
            ('student_id', 'in', list(students)), ('date', '<=', today),
            ('session_state', '=', 'done'), ('session_type', '=', 'lesson')], order='date desc', limit=1)
        currency = self.env.ref('base.VND')
        return {'as_of': fields.Date.to_string(today), 'date_label': today.strftime('%d/%m/%Y'),
                'month_label': today.strftime('%m/%Y'), 'currency_id': currency.id,
                'latest_lesson': latest.date.strftime('%d/%m/%Y') if latest else False,
                'low_threshold': get_param(self.env, 'fee_low_threshold', 300000),
                'counts': counts, 'student_count': len(rows), 'rows': rows,
                'summary': {'credit': sum(max(r['balance'] or 0, 0) for r in rows),
                            'debt': -sum(min(r['balance'] or 0, 0) for r in rows),
                            **{key: sum(v[key + '_amount'] for v in values)
                               for key in ['received', 'learned', 'refund']}},
                'trend': list(trend.values())}

    @api.model
    def dashboard_open_payment(self, student_id):
        self._dashboard_report('all', student_id)
        # A new report wraps relational records in NewId origins on access.
        # RPC actions must contain the persisted student ID for JSON transport.
        action = self.env['edu.student'].browse(student_id).action_new_payment()
        action.update(target='new')
        return action

    @api.model
    def dashboard_open_details(self, student_id):
        report = self._dashboard_report('all', student_id, persisted=True)
        report.action_refresh()
        return report.line_ids.action_details()

    @api.model
    def dashboard_open_report(self, mode='month'):
        if mode not in ('month', 'year'):
            raise ValidationError('Chế độ báo cáo không hợp lệ.')
        report = self.create({'display_mode': mode, 'student_state': 'all', **({'month': '12'} if mode == 'year' else {})})
        report.action_refresh()
        return report._view_action()


class TuitionTrackerLine(models.TransientModel):
    _name = 'edu.tuition.tracker.line'
    _inherit = ['edu.currency.mixin']
    _description = 'Dòng theo dõi học phí'
    _order = 'student_code,id'

    tracker_id = fields.Many2one('edu.tuition.tracker', required=True, ondelete='cascade')
    student_id = fields.Many2one('edu.student', readonly=True)
    student_code = fields.Char(compute='_compute_student_labels', store=True)
    student_name = fields.Char('Học viên', compute='_compute_student_labels', store=True)
    student_state = fields.Selection(related='student_id.state')
    coverage_start = fields.Date('Ngày đầu kỳ', readonly=True)
    coverage_month = fields.Integer(readonly=True)
    has_period_data = fields.Boolean(readonly=True)
    has_history = fields.Boolean(readonly=True)
    history_ids = fields.Many2many('edu.tuition.collection.history', string='Số thu theo Excel', readonly=True)
    payment_button = fields.Boolean(default=True, readonly=True)
    period_label = fields.Char(related='tracker_id.period_label')
    payment_ids = fields.Many2many('edu.tuition.payment', string='Phiếu thu / hoàn tiền', readonly=True)
    attendance_ids = fields.Many2many('edu.session.attendee', string='Buổi đã tính tiền', readonly=True)
    opening_amount = fields.Monetary('Số dư đầu kỳ', readonly=True)
    month_01 = fields.Monetary('T1', readonly=True)
    month_02 = fields.Monetary('T2', readonly=True)
    month_03 = fields.Monetary('T3', readonly=True)
    month_04 = fields.Monetary('T4', readonly=True)
    month_05 = fields.Monetary('T5', readonly=True)
    month_06 = fields.Monetary('T6', readonly=True)
    month_07 = fields.Monetary('T7', readonly=True)
    month_08 = fields.Monetary('T8', readonly=True)
    month_09 = fields.Monetary('T9', readonly=True)
    month_10 = fields.Monetary('T10', readonly=True)
    month_11 = fields.Monetary('T11', readonly=True)
    month_12 = fields.Monetary('T12', readonly=True)
    received_amount = fields.Monetary('Tổng thu', readonly=True)
    refund_amount = fields.Monetary('Đã hoàn', readonly=True)
    learned_amount = fields.Monetary('Tiền đã học', readonly=True)
    closing_amount = fields.Monetary('Số dư cuối kỳ', readonly=True)
    rounding_adjustment = fields.Monetary('Chênh làm tròn', readonly=True)
    fee_warning = fields.Selection([('out', 'Hết học phí'), ('low', 'Gần hết học phí')], string='Cảnh báo', readonly=True)
    data_note = fields.Char('Ghi chú dữ liệu', readonly=True)

    @api.depends('student_id.code', 'student_id.name', 'history_ids.source_student_code', 'history_ids.source_student_name')
    def _compute_student_labels(self):
        for line in self:
            source = line.history_ids[:1]
            line.student_code = line.student_id.code or source.source_student_code
            line.student_name = line.student_id.name or source.source_student_name

    def _check_report(self):
        self.ensure_one()
        self.check_access_rights('read')
        self.check_access_rule('read')
        self.tracker_id._check_ready()

    def action_new_payment(self):
        self._check_report()
        if not self.student_id:
            raise UserError('Dòng Excel này chưa liên kết với hồ sơ học viên để lập phiếu thu.')
        action = self.student_id.action_new_payment()
        action.update(target='new')
        return action

    def action_details(self):
        self._check_report()
        return {'type': 'ir.actions.act_window', 'name': '%s — %s' % (self.student_name, self.period_label),
                'res_model': self._name, 'res_id': self.id, 'view_mode': 'form', 'target': 'new',
                'views': [(self.env.ref('edu_gvnn.view_edu_tuition_tracker_detail_form').id, 'form')],
                'context': dict(self.env.context, form_view_initial_mode='readonly')}

    def action_view_month(self, month):
        self._check_report()
        if not isinstance(month, int) or not 1 <= month <= int(self.tracker_id.month):
            raise UserError('Tháng không nằm trong kỳ báo cáo.')
        start = date(self.tracker_id.year, month, 1)
        end = date(self.tracker_id.year, month, calendar.monthrange(self.tracker_id.year, month)[1])
        if self.tracker_id.as_of_date:
            end = min(end, self.tracker_id.as_of_date)
        history = self.history_ids.filtered(lambda line: line.month == start)
        if history:
            if not self.student_id:
                return {'type': 'ir.actions.act_window', 'name': '%s · %02d/%s' % (self.student_name, month, start.year),
                        'res_model': 'edu.tuition.collection.history', 'view_mode': 'tree', 'target': 'new',
                        'views': [(self.env.ref('edu_gvnn.view_edu_tuition_collection_history_tree').id, 'tree')],
                        'domain': [('id', 'in', history.ids)]}
            if self.tracker_id.display_mode == 'month':
                return self.action_details()
            report = self.tracker_id.create({'year': start.year, 'month': str(month), 'display_mode': 'month',
                'student_state': 'all', 'student_ids': [fields.Command.set(self.student_id.ids)]})
            report.action_refresh()
            return report.line_ids.action_details()
        if not self.has_period_data or end < self.coverage_start:
            raise UserError('Chưa có dữ liệu học phí của tháng này.')
        return {'type': 'ir.actions.act_window', 'name': 'Phiếu thu %s — %02d/%s' % (
            self.student_id.name, month, self.tracker_id.year), 'res_model': 'edu.tuition.payment',
            'view_mode': 'tree,form', 'target': 'new',
            'domain': [('student_id', '=', self.student_id.id), ('date', '>=', max(start, self.coverage_start)),
                       ('date', '<=', end), ('payment_type', '=', 'payment')],
            'context': {'default_student_id': self.student_id.id, 'default_payment_type': 'payment'}}

from datetime import timedelta

from odoo import api, fields, models
from odoo.exceptions import UserError


class EduCloneWeekWizard(models.TransientModel):
    _name = 'edu.clone.week.wizard'
    _description = 'Sao chép lịch học'

    copy_scope = fields.Selection([('week', 'Cả tuần'), ('day', 'Một ngày'), ('session', 'Một buổi')],
                                  string='Phạm vi sao chép', required=True, default='week')
    source_week_id = fields.Many2one('edu.week', 'Tuần nguồn', required=True)
    source_session_id = fields.Many2one('edu.session', 'Buổi nguồn')
    source_date = fields.Date('Ngày nguồn', compute='_compute_source_date', store=True, readonly=False)
    destination_week_id = fields.Many2one('edu.week', 'Tuần đích',
        compute='_compute_destination_week', store=True, readonly=False)
    destination_date = fields.Date('Ngày đích', compute='_compute_destination_date', store=True, readonly=False)
    source_day_name = fields.Char('Thứ nguồn', compute='_compute_day_names')
    destination_day_name = fields.Char('Thứ đích', compute='_compute_day_names')
    target_week_id = fields.Many2one('edu.week', 'Tuần đã tạo', readonly=True)
    new_week_number = fields.Integer('Số tuần mới', compute='_compute_new_number', store=True, readonly=False)
    new_date_from = fields.Date('Ngày bắt đầu tuần mới', compute='_compute_new_start', store=True, readonly=False)
    new_date_to = fields.Date('Ngày kết thúc', compute='_compute_new_date_to')
    include_cancelled = fields.Boolean('Lấy cả lịch của buổi đã nghỉ', default=True,
        help='Buổi sao chép được tạo ở trạng thái Chưa dạy.')
    source_count = fields.Integer('Số buổi nguồn', compute='_compute_counts')
    result = fields.Text('Kết quả', readonly=True)
    completed = fields.Boolean(readonly=True)
    created_ids = fields.Many2many('edu.session', readonly=True)

    @api.model
    def default_get(self, names):
        vals = super().default_get(names)
        Week = self.env['edu.week']
        selected = self.env['edu.session']
        if self.env.context.get('active_model') == 'edu.session':
            active_id = self.env.context.get('active_id')
            selected = selected.browse(self.env.context.get('active_ids') or ([active_id] if active_id else [])).exists()
        if vals.get('copy_scope') == 'session' and 'source_session_id' in names:
            if len(selected) == 1:
                vals.setdefault('source_session_id', selected.id)
            if vals.get('source_session_id'):
                selected = self.env['edu.session'].browse(vals['source_session_id']).exists()
        sources = selected.mapped('week_id')
        latest_session = self.env['edu.session'].search([], order='date desc,id desc', limit=1)
        source = sources if len(sources) == 1 else (latest_session.week_id or Week.search([], order='date_to desc', limit=1))
        if source and 'source_week_id' in names:
            vals.setdefault('source_week_id', source.id)
        dates = set(selected.mapped('date'))
        if len(dates) == 1 and 'source_date' in names:
            vals.setdefault('source_date', next(iter(dates)))
        return vals

    @api.depends('source_week_id')
    def _compute_source_date(self):
        for wizard in self:
            week = wizard.source_week_id
            monday = week.date_from + timedelta(days=(0 - week.date_from.weekday()) % 7) if week.date_from else False
            wizard.source_date = monday if monday and monday <= week.date_to else week.date_from

    @api.depends('source_week_id')
    def _compute_destination_week(self):
        for wizard in self:
            wizard.destination_week_id = self.env['edu.week'].search([
                ('date_from', '>', wizard.source_week_id.date_to)], order='date_from,id', limit=1
            ) if wizard.source_week_id.date_to else False

    @api.depends('source_date', 'source_session_id.date', 'destination_week_id', 'copy_scope')
    def _compute_destination_date(self):
        for wizard in self:
            week = wizard.destination_week_id
            start, end = week.date_from, week.date_to
            source_date = wizard.source_date
            if wizard.copy_scope == 'session':
                source_date = wizard.source_session_id.date
                if source_date and not week:
                    latest = self.env['edu.week'].search([], order='date_to desc,id desc', limit=1)
                    if latest:
                        start = latest.date_to + timedelta(days=1)
                        end = start + timedelta(days=6)
            day = start + timedelta(days=(source_date.weekday() - start.weekday()) % 7) \
                if source_date and start else False
            wizard.destination_date = day if day and day <= end else False

    @api.depends('source_date', 'destination_date')
    def _compute_day_names(self):
        names = ['Thứ Hai', 'Thứ Ba', 'Thứ Tư', 'Thứ Năm', 'Thứ Sáu', 'Thứ Bảy', 'Chủ nhật']
        for wizard in self:
            wizard.source_day_name = names[wizard.source_date.weekday()] if wizard.source_date else False
            wizard.destination_day_name = names[wizard.destination_date.weekday()] if wizard.destination_date else False

    @api.depends('source_week_id')
    def _compute_new_number(self):
        latest = self.env['edu.week'].search([], order='date_to desc', limit=1)
        for wizard in self:
            anchor = latest or wizard.source_week_id
            wizard.new_week_number = anchor.number + 1 if anchor else 1

    @api.depends('source_week_id')
    def _compute_new_start(self):
        latest = self.env['edu.week'].search([], order='date_to desc', limit=1)
        for wizard in self:
            anchor = latest or wizard.source_week_id
            wizard.new_date_from = anchor.date_to + timedelta(days=1) if anchor else fields.Date.context_today(wizard)

    @api.depends('new_date_from')
    def _compute_new_date_to(self):
        for wizard in self:
            wizard.new_date_to = wizard.new_date_from + timedelta(days=6) if wizard.new_date_from else False

    def _sessions(self, week, source=False):
        if not week:
            return self.env['edu.session']
        domain = [('date', '>=', week.date_from), ('date', '<=', week.date_to)]
        if source and not self.include_cancelled:
            domain.append(('state', '!=', 'cancel'))
        return self.env['edu.session'].search(domain, order='date,time_start,id')

    @api.depends('source_week_id', 'source_date', 'copy_scope', 'include_cancelled')
    def _compute_counts(self):
        for wizard in self:
            sessions = wizard._sessions(wizard.source_week_id, source=True)
            if wizard.copy_scope == 'day':
                sessions = sessions.filtered(lambda session: session.date == wizard.source_date)
            wizard.source_count = len(sessions)

    def _key(self, session, date):
        return (date, session.teacher_id.id, round(session.time_start * 60), round(session.time_end * 60),
                session.session_type, tuple(sorted(session.attendee_ids.student_id.ids)))

    def action_clone(self):
        self.ensure_one()
        if not self.env.user.has_group('edu_gvnn.group_edu_manager'):
            raise UserError('Chỉ quản lý GVNN được sao chép lịch học.')
        self.env.cr.execute('SELECT id FROM edu_clone_week_wizard WHERE id = %s FOR UPDATE', [self.id])
        self.invalidate_recordset()
        if self.completed:
            return self.action_open_created()
        # The new week and all its lessons must either succeed together or leave no changes.
        with self.env.cr.savepoint():
            if self.copy_scope == 'session':
                return self._clone_session()
            return self._clone_day() if self.copy_scope == 'day' else self._clone_week()

    def _clone_values(self, session, date):
        return {
            'date': date, 'teacher_id': session.teacher_id.id, 'session_type': session.session_type,
            'time_start': session.time_start, 'time_end': session.time_end,
            'student_hours': session.student_hours_base, 'teacher_hours': session.teacher_hours_base,
            'student_hours_base': session.student_hours_base, 'teacher_hours_base': session.teacher_hours_base,
            'extra_participants': session.extra_participants,
            'attendee_ids': [fields.Command.create({'student_id': attendee.student_id.id})
                             for attendee in session.attendee_ids],
        }

    def _clone_session(self):
        session = self.source_session_id.exists()
        date = self.destination_date
        source = self.source_week_id
        if not source or not session or session.week_id != source:
            raise UserError('Hãy chọn một buổi thuộc tuần nguồn.')
        session.check_access_rights('read')
        session.check_access_rule('read')
        if not date or date <= source.date_to:
            raise UserError('Ngày đích phải thuộc một tuần sau tuần nguồn.')
        Session = self.env['edu.session']
        Session._check_period_open(date)
        Week = self.env['edu.week']
        target = self.destination_week_id
        if not target:
            self.env.cr.execute('SELECT pg_advisory_xact_lock(87422, 1)')
            target = Week._get_week(date, create=False)
            if not target:
                latest = Week.search([], order='date_to desc,id desc', limit=1)
                if not latest or not latest.date_to < date <= latest.date_to + timedelta(days=7):
                    raise UserError('Hãy chọn một tuần đã có hoặc ngày thuộc tuần kế tiếp.')
                target = Week._get_week(date)
        if not target or not target.date_from <= date <= target.date_to:
            raise UserError('Ngày đích phải nằm trong tuần đích đã chọn.')
        # Version the destination row so concurrent copies retry against a fresh snapshot.
        self.env.cr.execute('UPDATE edu_week SET id = id WHERE id = %s', [target.id])
        Week._check_unlocked([date], target.ids)
        existing = Session.search([('date', '=', date), ('teacher_id', '=', session.teacher_id.id)])
        key = self._key(session, date)
        if any(self._key(other, date) == key for other in existing):
            raise UserError('Đã có buổi cùng khung giờ, giáo viên, lớp và học viên vào ngày đích.')
        created = Session.create(dict(self._clone_values(session, date), week_id=target.id, state='planned'))
        self.write({'completed': True, 'target_week_id': target.id,
                    'created_ids': [fields.Command.set(created.ids)]})
        return self.action_open_created()

    def _clone_day(self):
        source, target = self.source_week_id, self.destination_week_id
        if not source or not self.source_date or not source.date_from <= self.source_date <= source.date_to:
            raise UserError('Ngày nguồn phải nằm trong tuần nguồn đã chọn.')
        if not target or not self.destination_date or not target.date_from <= self.destination_date <= target.date_to:
            raise UserError('Hãy chọn tuần đích đã có và ngày đích nằm trong tuần đó.')
        if self.source_date == self.destination_date:
            raise UserError('Ngày nguồn và ngày đích phải khác nhau.')
        sessions = self._sessions(source, source=True).filtered(lambda session: session.date == self.source_date)
        if not sessions:
            raise UserError('Ngày nguồn không có buổi học phù hợp để sao chép.')
        # Serialize day copies on this existing week, without taking the video channel lock.
        self.env.cr.execute('SELECT id FROM edu_week WHERE id = %s FOR UPDATE', [target.id])
        Session = self.env['edu.session']
        Session._check_period_open(self.destination_date)
        existing = {self._key(session, session.date) for session in self._sessions(target)
                    if session.date == self.destination_date}
        values, skipped = [], 0
        for session in sessions:
            key = self._key(session, self.destination_date)
            if key in existing:
                skipped += 1
                continue
            values.append(self._clone_values(session, self.destination_date))
            existing.add(key)
        created = Session.create(values) if values else Session
        self.write({'completed': True, 'target_week_id': target.id,
            'created_ids': [fields.Command.set(created.ids)],
            'result': 'Đã sao chép %s buổi từ %s (tuần %s) sang %s (tuần %s); '
                      'bỏ qua %s buổi trùng lịch. Lịch nguồn và các buổi đã có được giữ nguyên.' % (
                          len(created), self.source_date.strftime('%d/%m/%Y'), source.number,
                          self.destination_date.strftime('%d/%m/%Y'), target.number, skipped)})
        return {'type': 'ir.actions.act_window', 'name': 'Kết quả sao chép lịch ngày',
                'res_model': self._name, 'res_id': self.id, 'view_mode': 'form', 'target': 'new'}

    def _clone_week(self):
        source = self.source_week_id
        sessions = self._sessions(source, source=True)
        if not sessions:
            raise UserError('Tuần nguồn không có buổi học phù hợp để sao chép.')
        if self.new_week_number <= 0 or not self.new_date_from:
            raise UserError('Hãy nhập số tuần mới lớn hơn 0 và ngày bắt đầu.')
        self.env.cr.execute('SELECT pg_advisory_xact_lock(87422, 1)')
        Week = self.env['edu.week']
        if Week.search_count([('number', '=', self.new_week_number)]):
            raise UserError('Số tuần này đã tồn tại. Hãy nhập số tuần mới khác.')
        if Week.search_count([('date_from', '<=', self.new_date_to), ('date_to', '>=', self.new_date_from)]):
            raise UserError('Ngày của tuần mới bị trùng với một tuần đã có. Hãy chọn ngày khác.')
        target = Week.create({'number': self.new_week_number, 'date_from': self.new_date_from,
                              'date_to': self.new_date_to})
        if not source or not target or source.date_to >= target.date_from:
            raise UserError('Hãy chọn tuần nguồn trước tuần đích. Hai tuần phải khác nhau.')
        if (source.date_to - source.date_from).days > 6 or (target.date_to - target.date_from).days != 6:
            raise UserError('Tuần nguồn không được quá 7 ngày; tuần đích phải đủ 7 ngày để giữ đúng thứ.')
        Session = self.env['edu.session']
        # Serialize clone requests for the destination without locking or editing the historical week.
        self.env.cr.execute('SELECT id FROM edu_week WHERE id = %s FOR UPDATE', [target.id])
        existing = set()
        values, skipped = [], 0
        for session in sessions:
            date = target.date_from + timedelta(days=(session.date.weekday() - target.date_from.weekday()) % 7)
            key = self._key(session, date)
            if key in existing:
                skipped += 1
                continue
            Session._check_period_open(date)
            values.append(self._clone_values(session, date))
            existing.add(key)
        created = Session.create(values) if values else Session
        self.write({'completed': True, 'target_week_id': target.id, 'created_ids': [fields.Command.set(created.ids)],
            'result': 'Đã tạo %s buổi từ tuần %s sang tuần %s; bỏ qua %s buổi trùng lịch. '
                      'Tuần nguồn được giữ nguyên.' % (
                          len(created), source.number, target.number, skipped)})
        return {'type': 'ir.actions.act_window', 'name': 'Kết quả sao chép lịch tuần',
                'res_model': self._name, 'res_id': self.id, 'view_mode': 'form', 'target': 'new'}

    def action_open_created(self):
        self.ensure_one()
        if self.copy_scope == 'session' and len(self.created_ids) == 1:
            return self.created_ids.get_formview_action()
        return {'type': 'ir.actions.act_window', 'name': 'Lịch học vừa sao chép',
                'res_model': 'edu.session', 'view_mode': 'tree,form',
                'domain': [('id', 'in', self.created_ids.ids)]}

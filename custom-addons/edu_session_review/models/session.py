import hashlib
import json

from odoo import api, fields, models
from odoo.exceptions import AccessError, UserError
from odoo.osv import expression
from odoo.addons.edu_video.models.job import parse_drive_url
from .report import clock


def student_review_alerts(report):
    """Pick warning entries from the student report already saved with each review."""
    headings = (
        'Có bằng chứng tham gia',
        'CẢNH BÁO: Chưa thấy học sinh trong bản ghi',
        'Chưa xác định được tình trạng tham gia',
    )
    lines = (report or '').splitlines()
    alerts = []
    student, observed_at = '', ''
    for index, line in enumerate(lines):
        if line.startswith(headings):
            student = lines[index - 1] if index else ''
            observed_at = ''
        if line.startswith('Mốc xuất hiện/join: Phần '):
            observed_at = line.split(': ', 1)[1]
        if line.startswith(('CẢNH BÁO: ', 'CẦN XÁC NHẬN: ')):
            tone = 'warning' if line.startswith('CẢNH BÁO: ') else 'muted'
            message = line.split(': ', 1)[1]
            if message.startswith('Vào trễ') and observed_at:
                message += '\nMốc xuất hiện: ' + observed_at
            if message.startswith('Dấu hiệu gián đoạn'):
                for detail in lines[index + 1:]:
                    if not detail or detail.startswith(('CẢNH BÁO: ', 'CẦN XÁC NHẬN: ')):
                        break
                    message += '\n' + detail
                    if detail.startswith('Phần '):
                        break
            alerts.append({'tone': tone, 'message': message, 'student': student})
    return sorted(alerts, key=lambda alert: alert['tone'] == 'muted')


class SessionReviewLink(models.Model):
    _inherit = 'edu.session'

    ai_review_ids = fields.One2many('edu.session.review', 'session_id', 'Lịch sử nhận xét AI',
                                    groups='edu_gvnn.group_edu_manager')
    ai_review_id = fields.Many2one('edu.session.review', compute='_compute_ai_review', compute_sudo=True,
                                   search='_search_ai_review',
                                   groups='edu_gvnn.group_edu_manager')
    ai_review_state = fields.Selection(related='ai_review_id.state', groups='edu_gvnn.group_edu_manager')
    ai_review_done = fields.Boolean('Đã có nhận xét', compute='_compute_ai_review_done', store=True,
        groups='edu_gvnn.group_edu_manager',
        help='Tự đánh dấu khi có ít nhất một báo cáo AI hoàn tất trong lịch sử buổi học.')
    ai_review_current = fields.Boolean(related='ai_review_id.source_current', groups='edu_gvnn.group_edu_manager')
    ai_review_summary = fields.Text(related='ai_review_id.summary', groups='edu_gvnn.group_edu_manager')
    ai_review_score = fields.Char(related='ai_review_id.score_display', groups='edu_gvnn.group_edu_manager')
    ai_review_time = fields.Char(related='ai_review_id.time_display', groups='edu_gvnn.group_edu_manager')
    ai_review_teaching_percent = fields.Float(related='ai_review_id.teaching_percent', groups='edu_gvnn.group_edu_manager')
    ai_review_sufficient_data = fields.Boolean(related='ai_review_id.sufficient_data', groups='edu_gvnn.group_edu_manager')
    ai_review_duration_warning = fields.Char(related='ai_review_id.teaching_duration_warning', groups='edu_gvnn.group_edu_manager')
    ai_review_duration_severity = fields.Selection(
        related='ai_review_id.teaching_duration_severity', groups='edu_gvnn.group_edu_manager')
    ai_review_list_status = fields.Json(compute='_compute_ai_review_list_status', groups='edu_gvnn.group_edu_manager')
    ai_student_report = fields.Text(related='ai_review_id.student_report', groups='edu_gvnn.group_edu_manager')
    ai_student_alert_count = fields.Integer(related='ai_review_id.student_alert_count', groups='edu_gvnn.group_edu_manager')
    ai_review_list_metrics = fields.Json(
        compute='_compute_ai_review_list_metrics', groups='edu_gvnn.group_edu_manager')
    ai_review_list_details = fields.Json(
        compute='_compute_ai_review_list_details', groups='edu_gvnn.group_edu_manager')

    @api.model
    def get_view(self, view_id=None, view_type='form', **options):
        if view_type == 'tree' and view_id and not self.env.user.has_group('edu_gvnn.group_edu_manager'):
            review_view = self.env.ref('edu_session_review.view_session_ai_review_tree', raise_if_not_found=False)
            if review_view and view_id == review_view.id:
                raise AccessError('Chỉ Quản lý có quyền xem danh sách Nhận xét AI.')
        return super().get_view(view_id, view_type, **options)

    @api.depends('ai_review_id.state', 'ai_review_id.source_current', 'ai_review_id.time_display',
                 'ai_review_id.sufficient_data', 'ai_review_id.score_display', 'ai_review_id.score_available',
                 'ai_review_id.teaching_duration_severity', 'ai_review_id.teaching_duration_minimum',
                 'ai_review_id.score_total')
    def _compute_ai_review_list_metrics(self):
        for session in self:
            review = session.ai_review_id
            if not review or review.state != 'done' or not review.source_current:
                session.ai_review_list_metrics = False
                continue
            score_severity = False
            if review.score_available:
                score_severity = 'success' if review.score_total >= 8 else (
                    'warning' if review.score_total >= 6 else 'danger')
            session.ai_review_list_metrics = {
                'time': review.time_display if review.sufficient_data else False,
                'score': review.score_display.replace('.', ',') if review.score_available else False,
                'severity': review.teaching_duration_severity or (
                    'success' if review.teaching_duration_minimum else False),
                'score_severity': score_severity,
            }

    @api.depends('ai_review_list_metrics', 'ai_review_id.state', 'ai_review_id.source_current',
                 'ai_review_id.sufficient_data', 'ai_review_id.teaching_duration_warning',
                 'ai_review_id.teaching_duration_severity', 'ai_review_id.student_report', 'ai_review_list_status')
    def _compute_ai_review_list_details(self):
        for session in self:
            review = session.ai_review_id
            if not review or review.state != 'done' or not review.source_current:
                session.ai_review_list_details = {
                    'status': session.ai_review_list_status or {'label': 'Chưa phân tích', 'tone': 'muted'},
                }
                continue
            alerts = student_review_alerts(review.student_report)
            if review.teaching_duration_warning:
                alerts.insert(0, {
                    'tone': review.teaching_duration_severity,
                    'message': review.teaching_duration_warning,
                })
            session.ai_review_list_details = {
                **(session.ai_review_list_metrics or {}),
                'alerts': alerts,
                'status': {'label': 'Chưa ghi nhận cảnh báo' if review.sufficient_data else 'Chưa đủ dữ liệu',
                           'tone': 'muted'},
            }

    @api.depends('ai_review_id', 'ai_review_id.state', 'ai_review_id.source_current',
                 'ai_review_id.teaching_duration_warning', 'ai_review_id.teaching_duration_severity',
                 'ai_review_id.teaching_minutes')
    def _compute_ai_review_list_status(self):
        for session in self:
            review = session.ai_review_id
            status = False
            if review:
                if review.state == 'done' and review.source_current:
                    warning = review.teaching_duration_warning
                    status = {
                        'tone': review.teaching_duration_severity or 'success',
                        'icon': 'fa-exclamation-triangle' if warning else 'fa-check-circle',
                        'label': '%s < %s′' % (clock(review.teaching_minutes * 60), review.teaching_duration_minimum)
                                 if warning else 'Đã có',
                        'caption': 'Kiểm tra ngay' if review.teaching_duration_severity == 'danger'
                                   else 'Cần kiểm tra' if warning else '',
                        'title': warning or 'Đã có nhận xét AI. Bấm để xem báo cáo chi tiết.',
                    }
                else:
                    label, icon, tone = {
                        'done': ('Kết quả cũ', 'fa-history', 'muted'),
                        'failed': ('Lỗi phân tích', 'fa-exclamation-circle', 'danger'),
                        'cancelled': ('Đã hủy', 'fa-ban', 'muted'),
                    }.get(review.state, ('Đang xử lý', 'fa-clock-o', 'muted'))
                    status = {'label': label, 'icon': icon, 'tone': tone, 'caption': '',
                              'title': 'Kết quả không còn khớp dữ liệu buổi học. Bấm để xem báo cáo cũ.'
                                       if review.state == 'done' else 'Bấm để xem trạng thái và chi tiết phân tích AI.'}
            session.ai_review_list_status = status

    def _review_roster(self):
        self.ensure_one()
        rows = []
        for attendee in self.attendee_ids.sorted('id'):
            student = attendee.student_id
            aliases = list(dict.fromkeys(' '.join(name.split()) for name in
                (student.name_en or '', student.name_vi or '') if name.strip()))
            rows.append({'key': 'student_%s' % student.id,
                         'label': ' / '.join(aliases) or 'Học sinh #%s' % student.id, 'aliases': aliases})
        return rows

    def action_open_ai_review(self):
        self.ensure_one()
        self.ai_review_id._manager()
        return self.ai_review_id.get_formview_action()

    @api.depends('ai_review_ids', 'ai_review_ids.state')
    def _compute_ai_review(self):
        for session in self:
            reports = session.ai_review_ids.sorted('id', reverse=True)
            session.ai_review_id = reports.filtered(lambda review: review.state == 'done')[:1] or reports[:1]

    @api.model
    def _search_ai_review(self, operator, value):
        """Find lessons by the report _compute_ai_review selects.

        Odoo also calls this when a report changes, to find the lessons to refresh.
        """
        Review = self.env['edu.session.review']
        negative = operator in ('!=', 'not in', 'not like', 'not ilike', 'not any')
        if negative:
            operator = expression.TERM_OPERATORS_NEGATION[operator]
        with_empty = False
        if operator == 'any' and isinstance(value, (list, tuple)):
            review_ids = Review.search(value).ids
        elif isinstance(value, str):
            review_ids = Review.search([('name', operator, value)]).ids
        else:
            values = [value] if isinstance(value, int) or value is None else list(value)
            review_ids = [review_id for review_id in values if review_id]
            with_empty = len(review_ids) < len(values)
        session_ids = []
        if review_ids:
            Review.flush_model(['session_id', 'state'])
            self.env.cr.execute("""
                SELECT session_id FROM (
                    SELECT DISTINCT ON (session_id) session_id, id
                      FROM edu_session_review
                     WHERE session_id IN (SELECT session_id FROM edu_session_review WHERE id IN %s)
                     ORDER BY session_id, (state = 'done') DESC, id DESC
                ) selected WHERE id IN %s""", (tuple(review_ids), tuple(review_ids)))
            session_ids = [row[0] for row in self.env.cr.fetchall()]
        result = [('id', 'in', session_ids)]
        if with_empty:
            result = expression.OR([result, [('ai_review_ids', '=', False)]])
        return ['!'] + expression.normalize_domain(result) if negative else result

    @api.depends('ai_review_ids', 'ai_review_ids.state')
    def _compute_ai_review_done(self):
        for session in self:
            session.ai_review_done = any(review.state == 'done' for review in session.ai_review_ids)

    def _review_sources(self):
        self.ensure_one()
        return [part for part in self._recording_parts() if part['drive']]

    def _review_signature(self):
        return hashlib.sha256(json.dumps([(part['number'], part['drive']) for part in self._review_sources()],
                                        ensure_ascii=True).encode()).hexdigest()

    def _queue_ai_review(self, force=False):
        self.ensure_one()
        self._check_week_unlocked()
        # The week guard also locks the session row. Re-read after waiting for it.
        self.invalidate_recordset(['ai_review_id', 'ai_review_ids'])
        selected = self.sudo().ai_review_id
        if selected.state == 'done':
            return selected
        config = self.env.ref('edu_video.config_default').sudo()
        config._review_ready()
        sources = self._review_sources()
        if self.state == 'cancel' or not sources:
            raise UserError('Cần buổi học chưa nghỉ và có ít nhất một link Drive để phân tích.')
        if len(sources) > 10:
            raise UserError('Một báo cáo hỗ trợ tối đa 10 phần video.')
        signature = self._review_signature()
        Review = self.env['edu.session.review'].sudo()
        previous = Review.search([('session_id', '=', self.id), ('source_signature', '=', signature)], limit=1)
        roster = self._review_roster()
        planned = max(0, (self.time_end - self.time_start) * 60)
        if previous.state in ('queued', 'processing', 'analyzing'):
            return previous
        Review.search([('session_id', '=', self.id), ('state', '=', 'queued'),
                       ('source_signature', '!=', signature)]).write({'state': 'cancelled', 'cleanup_pending': True})
        commands = []
        for part in sources:
            file_id, resource_key = parse_drive_url(part['drive'])
            commands.append(fields.Command.create({'number': part['number'], 'source_url': part['drive'],
                                                    'file_id': file_id, 'resource_key': resource_key}))
        return Review.create({'name': 'Nhận xét AI — %s' % self.display_name,
            'session_id': self.id, 'source_signature': signature, 'model_name': config.review_model,
            'execution_mode': config.review_execution, 'source_policy': 'youtube_first',
            'requested_by': self.env.uid, 'part_ids': commands,
            'roster_snapshot': roster, 'planned_minutes': planned})

    def action_analyze_lesson(self):
        if not self.env.user.has_group('edu_gvnn.group_edu_manager'):
            raise AccessError('Chỉ quản lý GVNN được phân tích buổi học.')
        self.check_access_rights('write')
        self.check_access_rule('write')
        review = self._queue_ai_review(force=True)
        return {'type': 'ir.actions.act_window', 'res_model': 'edu.session.review',
                'res_id': review.id, 'view_mode': 'form', 'target': 'current'}

    def _auto_queue_ai_review(self):
        config = self.env.ref('edu_video.config_default').sudo()
        if config.review_enabled and config.review_auto and config.review_api_key:
            for session in self.filtered(lambda rec: rec.state != 'cancel' and rec._review_sources()):
                # A bad/missing source must not prevent attendance edits or YouTube upload.
                try:
                    with self.env.cr.savepoint():
                        session._queue_ai_review()
                except UserError:
                    pass

    @api.model_create_multi
    def create(self, vals_list):
        sessions = super().create(vals_list)
        sessions._auto_queue_ai_review()
        return sessions

    def write(self, vals):
        result = super().write(vals)
        if 'google_drive_url' in vals or 'recording_part_ids' in vals:
            self._auto_queue_ai_review()
        return result


class RecordingReviewLink(models.Model):
    _inherit = 'edu.session.recording.part'

    @api.model_create_multi
    def create(self, vals_list):
        parts = super().create(vals_list)
        parts.session_id._auto_queue_ai_review()
        return parts

    def write(self, vals):
        result = super().write(vals)
        if 'google_drive_url' in vals or 'number' in vals:
            self.session_id._auto_queue_ai_review()
        return result

    def unlink(self):
        sessions = self.session_id
        result = super().unlink()
        sessions._auto_queue_ai_review()
        return result


class ReviewWeekLock(models.Model):
    _inherit = 'edu.week'

    def _check_lock_ready(self):
        super()._check_lock_ready()
        sessions = self.env['edu.session'].sudo().search(self._session_domain())
        reviews = self.env['edu.session.review'].sudo().search([
            ('session_id', 'in', sessions.ids), ('state', 'in', ['queued', 'processing', 'analyzing'])])
        for review in reviews:
            self.env.cr.execute('SELECT pg_try_advisory_xact_lock(%s, %s)', [87425, review.id])
            if not self.env.cr.fetchone()[0]:
                raise UserError('Nhận xét AI đang xử lý. Chờ tới điểm an toàn trước khi khóa tuần.')
        if any(review.state in ('processing', 'analyzing') for review in reviews):
            raise UserError('Tuần còn nhận xét AI đang xử lý. Chờ tác vụ hoàn tất trước khi khóa tuần.')

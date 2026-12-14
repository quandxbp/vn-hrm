from odoo import api, fields, models

from .review import STAGE_LABELS


class SessionReviewMonitor(models.Model):
    _inherit = 'edu.session.review'

    session_date = fields.Date('Ngày học', related='session_id.date', readonly=True)
    teacher_id = fields.Many2one(related='session_id.teacher_id', string='Giáo viên', readonly=True)
    week_id = fields.Many2one(related='session_id.week_id', string='Tuần', readonly=True)
    monitor_part_count = fields.Integer('Số video', compute='_compute_monitor_progress')
    monitor_upload_percent = fields.Float('Tải lên Gemini (%)', compute='_compute_monitor_progress',
        help='Tỷ lệ byte video Gemini đã nhận. 100% tải lên không có nghĩa đã có nhận xét; xem cột Trạng thái.')
    monitor_stage = fields.Selection(
        [('queued', 'Chờ xử lý'), *STAGE_LABELS.items(), ('complete', 'Hoàn tất')],
        string='Bước xử lý', compute='_compute_monitor_status')
    monitor_retry_at = fields.Datetime('Thử lại lúc', compute='_compute_monitor_status')
    monitor_message = fields.Text('Lỗi / Lý do chờ', compute='_compute_monitor_status')

    @api.depends('state', 'part_ids', 'part_ids.total_bytes', 'part_ids.uploaded_bytes', 'part_ids.state')
    def _compute_monitor_progress(self):
        for review in self:
            review.monitor_part_count = len(review.part_ids)
            total = sum(review.part_ids.mapped('total_bytes'))
            received = sum(min(max(part.uploaded_bytes, 0), part.total_bytes)
                           for part in review.part_ids if part.total_bytes > 0)
            review.monitor_upload_percent = (100 if review.state == 'done' else
                min(100, 100 * received / total) if total > 0 and all(
                    part.total_bytes > 0 for part in review.part_ids) else 0)

    @api.depends('state', 'last_stage', 'last_error_stage', 'error', 'wait_reason', 'next_attempt')
    def _compute_monitor_status(self):
        for review in self:
            review.monitor_stage = ('complete' if review.state == 'done' else
                (review.last_error_stage or review.last_stage or 'queued') if review.state == 'failed' else
                review.last_stage or 'queued')
            review.monitor_message = (review.wait_reason if review.state in ('queued', 'processing', 'analyzing') else False) or review.error
            review.monitor_retry_at = (review.next_attempt if (review.error or review.wait_reason) and
                review.state in ('queued', 'processing', 'analyzing') else False)

    def action_refresh_monitor(self):
        self._manager()
        return {'type': 'ir.actions.client', 'tag': 'reload'}

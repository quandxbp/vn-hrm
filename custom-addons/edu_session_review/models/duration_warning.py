from odoo import api, fields, models

from .report import clock


class ReviewDurationWarning(models.Model):
    _inherit = 'edu.session.review'

    teaching_duration_warning = fields.Char(
        'Cảnh báo thời gian giảng dạy', compute='_compute_teaching_duration_warning')
    teaching_duration_minimum = fields.Integer(compute='_compute_teaching_duration_warning')
    teaching_duration_severity = fields.Selection(
        [('warning', 'Cần kiểm tra'), ('danger', 'Cảnh báo đỏ')],
        compute='_compute_teaching_duration_warning')

    @api.depends('state', 'source_current', 'sufficient_data', 'teaching_minutes',
                 'session_id.time_start', 'session_id.time_end')
    def _compute_teaching_duration_warning(self):
        for review in self:
            review.teaching_duration_warning = False
            review.teaching_duration_minimum = 0
            review.teaching_duration_severity = False
            if review.state != 'done' or not review.source_current or not review.sufficient_data:
                continue
            # Compare with the lesson's scheduled duration, not recording length
            # or the editable reference minutes / billing factors.
            planned = ((review.session_id.time_end - review.session_id.time_start) % 24) * 60
            limits = next(((yellow, red) for duration, yellow, red in ((30, 25, 20), (60, 50, 45))
                           if abs(planned - duration) < 0.001), None)
            if not limits:
                continue
            yellow, red = limits
            seconds = round(review.teaching_minutes * 60)
            review.teaching_duration_minimum = yellow
            if seconds >= yellow * 60:
                continue
            severity, threshold, action = (
                ('danger', red, 'cần kiểm tra ngay') if seconds < red * 60
                else ('warning', yellow, 'cần kiểm tra'))
            review.teaching_duration_minimum = threshold
            review.teaching_duration_severity = severity
            review.teaching_duration_warning = (
                'Dạy dưới %s phút, %s. Thực dạy: %s (phút:giây), tiết học: %s phút.'
                % (threshold, action, clock(seconds), round(planned)))

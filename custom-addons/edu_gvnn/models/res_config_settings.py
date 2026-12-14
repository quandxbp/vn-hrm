# -*- coding: utf-8 -*-
from odoo import api, fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    edu_block_minutes = fields.Integer(
        'Số phút mỗi buổi', config_parameter='edu_gvnn.block_minutes', default=30)
    edu_block_price = fields.Monetary(
        'Đơn giá thu cho 0,5 hệ số', currency_field='edu_currency_id', default=100000)
    edu_default_blocks = fields.Integer(
        'Số buổi mặc định trên phiếu thu', config_parameter='edu_gvnn.default_blocks', default=20)
    edu_currency_id = fields.Many2one('res.currency', compute='_compute_edu_currency_id')

    edu_fee_low_threshold = fields.Monetary(
        'Ngưỡng gần hết học phí', currency_field='edu_currency_id', default=300000)
    edu_absent_weeks = fields.Integer(
        'Số tuần nghỉ liên tiếp để cảnh báo đỏ', config_parameter='edu_gvnn.absent_weeks', default=3)
    edu_stop_suggest_weeks = fields.Integer(
        'Số tuần nghỉ để gợi ý ngưng học', config_parameter='edu_gvnn.stop_suggest_weeks', default=4)

    def _compute_edu_currency_id(self):
        for settings in self:
            settings.edu_currency_id = self.env.ref('base.VND')

    @api.model
    def get_values(self):
        # Odoo 17 config_parameter does not support fields.Monetary.
        values = super().get_values()
        params = self.env['ir.config_parameter'].sudo()
        values.update(edu_block_price=float(params.get_param('edu_gvnn.block_price', 100000)),
                      edu_fee_low_threshold=float(params.get_param('edu_gvnn.fee_low_threshold', 300000)))
        return values

    def set_values(self):
        super().set_values()
        params = self.env['ir.config_parameter'].sudo()
        params.set_param('edu_gvnn.block_price', self.edu_block_price)
        params.set_param('edu_gvnn.fee_low_threshold', self.edu_fee_low_threshold)
        students = self.env['edu.student'].search([])
        students.modified(['balance', 'state'])

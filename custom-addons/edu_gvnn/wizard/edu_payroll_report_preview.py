from odoo import api, fields, models


class EduPayrollReportPreview(models.TransientModel):
    _name = 'edu.payroll.report.preview'
    _description = 'Xem trước bảng đối soát lương'

    period_id = fields.Many2one('edu.payroll.period', required=True, readonly=True, ondelete='cascade')
    kind = fields.Selection([('agency', 'Agency'), ('direct', 'GV trực tiếp')], required=True, readonly=True)
    preview_html = fields.Html(compute='_compute_preview_html', sanitize=False)

    @api.depends('period_id', 'kind')
    def _compute_preview_html(self):
        for wizard in self:
            period = wizard.period_id
            wizard.preview_html = self.env['ir.ui.view']._render_template('edu_gvnn.payroll_report_body', {
                'o': period,
                'report': period._payroll_report_data(wizard.kind),
                'preview': True,
            }) if period and wizard.kind else False

    def action_print(self):
        self.ensure_one()
        self.check_access_rights('read')
        self.check_access_rule('read')
        self.period_id.check_access_rights('read')
        self.period_id.check_access_rule('read')
        report = self.env.ref('edu_gvnn.action_report_edu_payroll_' + self.kind)
        return report.report_action(self.period_id, config=False)

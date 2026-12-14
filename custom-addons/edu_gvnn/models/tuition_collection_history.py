from odoo import api, fields, models
from odoo.exceptions import ValidationError


class TuitionCollectionHistory(models.Model):
    """Monthly Excel totals kept outside the transactional tuition ledger."""

    _name = 'edu.tuition.collection.history'
    _inherit = 'edu.currency.mixin'
    _description = 'Lịch sử thu học phí theo tháng'
    _order = 'month desc, source_student_name, id'
    _rec_name = 'source_student_name'

    student_id = fields.Many2one('edu.student', string='Hồ sơ học viên', index=True, ondelete='set null', readonly=True)
    source_student_code = fields.Char('Mã học viên Excel', required=True, index=True, readonly=True)
    source_student_name = fields.Char('Học viên theo Excel', required=True, readonly=True)
    month = fields.Date('Tháng thu', required=True, index=True, readonly=True)
    month_label = fields.Char('Tháng', compute='_compute_month_label')
    coverage_through = fields.Date('Chốt đến', required=True, readonly=True)
    amount = fields.Monetary('Đã thu theo Excel', required=True, readonly=True)
    source_ref = fields.Char('Ô nguồn Excel', required=True, readonly=True)

    _sql_constraints = [
        ('student_month_uniq', 'unique(source_student_code, month)', 'Khoản thu tháng của mã Excel này đã có.'),
    ]

    @api.depends('month')
    def _compute_month_label(self):
        for line in self:
            line.month_label = line.month.strftime('%m/%Y') if line.month else False

    @api.constrains('month', 'coverage_through')
    def _check_month(self):
        for line in self:
            if line.month.day != 1 or line.coverage_through.replace(day=1) != line.month:
                raise ValidationError('Ngày chốt phải nằm trong tháng thu.')


class EduStudent(models.Model):
    _inherit = 'edu.student'

    tuition_collection_history_ids = fields.One2many(
        'edu.tuition.collection.history', 'student_id', string='Lịch sử thu theo tháng', readonly=True)

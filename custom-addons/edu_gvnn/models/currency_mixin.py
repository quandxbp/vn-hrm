from odoo import fields, models, tools


class EduCurrencyMixin(models.AbstractModel):
    _name = 'edu.currency.mixin'
    _description = 'Tiền tệ GVNN'

    currency_id = fields.Many2one('res.currency', string='Tiền tệ', compute='_compute_currency_id')

    def _compute_currency_id(self):
        for record in self:
            record.currency_id = self.env.ref('base.VND')

    def _auto_init(self):
        # The finance SQL view depends on these columns. Drop it only while
        # migrating Float -> Monetary; its model.init() recreates it afterward.
        if self._table in ('edu_tuition_payment', 'edu_session_attendee', 'edu_session', 'edu_other_expense'):
            columns = [name for name, field in self._fields.items()
                       if field.type == 'monetary' and field.store and not field.inherited]
            self.env.cr.execute("""SELECT 1 FROM information_schema.columns
                WHERE table_schema='public' AND table_name=%s AND column_name=ANY(%s)
                  AND data_type='double precision' LIMIT 1""", [self._table, columns])
            if self.env.cr.fetchone():
                tools.drop_view_if_exists(self.env.cr, 'edu_report_finance')
        result = super()._auto_init()
        # Web currency metadata only includes active currencies. Keep VND
        # available to native monetary widgets without changing company currency.
        if self._auto:
            currency = self.env.ref('base.VND')
            if not currency.active:
                currency.active = True
        return result

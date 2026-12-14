from odoo import SUPERUSER_ID, api
from odoo.addons.edu_gvnn.tools import BILLING_UNIT_AMOUNT


def migrate(cr, version):
    env = api.Environment(cr, SUPERUSER_ID, dict(tracking_disable=True))
    sessions = env['edu.session'].search([('paid', '=', False)]).filtered(lambda s: not s.locked)
    sessions._update_teacher_rate()
    attendees = sessions.mapped('attendee_ids')
    attendees.write({'block_price': BILLING_UNIT_AMOUNT * 0.5})
    sessions._compute_teacher_amount()
    attendees._compute_charge()
    env['edu.payroll.period'].search([('state', '=', 'open')]).action_compute()

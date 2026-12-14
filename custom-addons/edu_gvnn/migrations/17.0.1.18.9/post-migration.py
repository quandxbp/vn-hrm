from odoo import SUPERUSER_ID, api


def migrate(cr, version):
    env = api.Environment(cr, SUPERUSER_ID, {'tracking_disable': True})
    # Only testing changes in this release. Paid/locked lessons keep their snapshot.
    sessions = env['edu.session'].search([('session_type', '=', 'testing'), ('paid', '=', False)])
    sessions.filtered(lambda s: not s.locked)._update_teacher_rate()
    env['edu.payroll.period'].search([('state', '=', 'open')]).action_compute()

"""Preserve imported factors and every locked financial snapshot."""
import logging

from odoo import SUPERUSER_ID, api

_logger = logging.getLogger(__name__)


def migrate(cr, version):
    env = api.Environment(cr, SUPERUSER_ID, dict(tracking_disable=True))
    sessions = env['edu.session'].search([('paid', '=', False)])
    # An open session may still belong to a locked month in a damaged old dataset.
    sessions = sessions.filtered(lambda session: not session.locked)
    sessions.filtered(lambda session: not session.teacher_rate)._update_teacher_rate()
    sessions.mapped('attendee_ids')._compute_charge()
    env['edu.payroll.period'].search([('state', '=', 'open')]).action_compute()
    _logger.info('Monetary factor migration: %s open sessions; locked snapshots preserved', len(sessions))

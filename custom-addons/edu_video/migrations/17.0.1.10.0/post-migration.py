from odoo import SUPERUSER_ID, api


def migrate(cr, version):
    env = api.Environment(cr, SUPERUSER_ID, {})
    env['edu.video.config'].search([]).write({'auto_upload': False})
    # Keep existing requests, progress, retry receipts and processing_enabled untouched.

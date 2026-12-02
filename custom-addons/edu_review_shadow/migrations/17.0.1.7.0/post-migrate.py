"""Recompute the video/attendance check so existing reports use the teacher calls (17.0.1.7.0).
Adding a dependency does not recompute a stored field; only student_check* are written.
On production this was run by hand right after the upgrade (02/12/2026)."""
from odoo import SUPERUSER_ID, api


def migrate(cr, version):
    env = api.Environment(cr, SUPERUSER_ID, {})
    Review = env['edu.session.review']
    reviews = Review.search([('state', '=', 'done')])
    for name in ('student_check', 'student_check_count'):
        env.add_to_compute(Review._fields[name], reviews)
    reviews._recompute_recordset(['student_check', 'student_check_count'])

from odoo import SUPERUSER_ID, api
from odoo.exceptions import UserError


RATES = {
    'SMITH': (115000, 135000), 'STEPHAN': (250000, 250000),
    'HASIN': (210000, 220000), 'BENARD': (100000, 100000),
    'HOPE': (100000, 100000), 'ZAHRA': (100000, 100000),
}


def migrate(cr, version):
    env = api.Environment(cr, SUPERUSER_ID, {'tracking_disable': True})
    # Seed the confirmed agreement without rewriting historical closed lessons.
    # SQL permits defining a past agreement even if that month is already closed;
    # the regular UI guards remain in force and no paid/locked session is changed.
    for teacher in env['edu.teacher'].with_context(active_test=False).search([('name', 'in', list(RATES))]):
        single, pair = RATES[teacher.name]
        existing = env['edu.teacher.rate'].search([
            ('teacher_id', '=', teacher.id), ('date_from', '=', '2026-01-01')])
        if existing:
            if (existing.rate, existing.rate_pair) != (single, pair):
                raise UserError('Đơn giá 01/01/2026 của %s đã khác bảng giá xác nhận; cần đối chiếu trước nâng cấp.' % teacher.name)
            continue
        cr.execute("""INSERT INTO edu_teacher_rate
            (teacher_id,date_from,rate,rate_pair,rate_testing,note,create_uid,write_uid,create_date,write_date)
            VALUES (%s,'2026-01-01',%s,%s,%s,%s,%s,%s,now() AT TIME ZONE 'UTC',now() AT TIME ZONE 'UTC')""",
            [teacher.id, single, pair, pair, 'Bảng giá xác nhận 09/11/2026; tính cho số nhập 1,0.', SUPERUSER_ID, SUPERUSER_ID])
    env['edu.teacher.rate'].invalidate_model()
    env['edu.teacher'].invalidate_model(['rate_ids', 'current_rate', 'current_rate_pair', 'current_rate_testing'])
    sessions = env['edu.session'].search([('paid', '=', False)]).filtered(lambda s: not s.locked)
    sessions._update_teacher_rate()
    sessions._compute_teacher_amount()
    env['edu.payroll.period'].search([('state', '=', 'open')]).action_compute()

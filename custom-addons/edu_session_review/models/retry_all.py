from datetime import timedelta

from odoo import fields, models
from odoo.exceptions import UserError

from .review import LOCK


class ReviewRetryAllWizard(models.TransientModel):
    _inherit = 'edu.retry.all.wizard'

    target_model = fields.Selection(selection_add=[('edu.session.review', 'Nhận xét AI')],
                                    ondelete={'edu.session.review': 'cascade'})


class ReviewRetryAll(models.Model):
    _inherit = 'edu.session.review'

    manual_retry_at = fields.Datetime('Lần xếp hàng lại thủ công', readonly=True, copy=False)

    def action_retry_all(self):
        self._manager()
        return self.env['edu.retry.all.wizard']._open(self._name)

    def _retry_all_eligible(self):
        self.ensure_one()
        self.check_access_rights('read')
        self.check_access_rule('read')
        self = self.sudo()
        if (self.state != 'failed' or self.execution_mode != 'sync' or self.analysis_started
                or self.provider_response or self.result_json or not self.part_ids
                or self.session_id.week_locked or self.session_id.state == 'cancel'
                or self.session_id.ai_review_id != self or not self.source_current):
            return False
        if self.last_error_stage == 'inference':
            return self.last_error_type in {'HTTP_%s' % n for n in (400, 401, 403, 404, 429, 500, 502, 503, 504)}
        return True

    def _retry_all_plan(self):
        self._manager()
        failed = self.search([('state', '=', 'failed')])
        return failed, failed.filtered(lambda r: r._retry_all_eligible())

    def _retry_all_confirm(self):
        self._manager()
        self.env.cr.execute('SELECT pg_try_advisory_xact_lock(%s,0)', [LOCK])
        if not self.env.cr.fetchone()[0]:
            raise UserError('Worker AI đang xử lý một yêu cầu. Hãy Retry All sau khi tác vụ đó hoàn tất.')
        failed, eligible = self._retry_all_plan()
        config, now = self._config(), fields.Datetime.now()
        count = 0
        for review in eligible:
            self.env.cr.execute('SELECT pg_try_advisory_xact_lock(%s,%s)', [LOCK, review.id])
            if not self.env.cr.fetchone()[0]:
                continue
            review.invalidate_recordset()
            if not review._retry_all_eligible():
                continue
            history = list(review.night_history or [])
            history.append({'at': str(now), 'event': 'manual_retry_all', 'model': review.model_name,
                            'error': (review.error or '')[:1000], 'error_type': review.last_error_type,
                            'error_stage': review.last_error_stage, 'attempts': review.attempts})
            old = (review.manual_retry_at or review.create_date) < now - timedelta(hours=20)
            # Gemini files expire. Keep valid recent progress, refresh missing/old
            # files through the ordinary checksum/download/upload worker pipeline.
            refresh = review.part_ids.sudo().filtered(lambda p: old or p.state in ('ready', 'waiting') and not p.gemini_name)
            refresh.sudo().write({'state': 'download', 'total_bytes': 0, 'uploaded_bytes': 0,
                                 'upload_url': False, 'gemini_name': False, 'gemini_uri': False})
            review.sudo().write({'state': 'queued', 'attempts': 0, 'error': False, 'wait_reason': False,
                'last_error_stage': False, 'last_error_type': False, 'cleanup_pending': False,
                'next_attempt': max(now, config.review_cooldown_until or now),
                'model_name': config.review_model, 'manual_retry_at': now,
                'night_recovery_active': False, 'night_status': 'none', 'night_next_at': False,
                'night_history': history})
            count += 1
        return count, len(failed) - count

    def _expired(self):
        if (self.execution_mode == 'sync' and self.manual_retry_at and not self.night_recovery_active
                and not self._config().review_off_peak_only):
            return self.manual_retry_at < fields.Datetime.now() - timedelta(hours=24)
        return super()._expired()

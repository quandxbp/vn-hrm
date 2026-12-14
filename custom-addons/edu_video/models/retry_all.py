from odoo import api, fields, models
from odoo.exceptions import AccessError, UserError

from .job import parse_drive_url


class VideoRetryAll(models.Model):
    _inherit = 'edu.video.job'

    def _retry_all_manager(self):
        if not self.env.user.has_group('edu_gvnn.group_edu_manager'):
            raise AccessError('Chỉ quản lý GVNN được Retry All.')
        self.check_access_rights('read')
        self.check_access_rule('read')

    def action_retry_all(self):
        self._retry_all_manager()
        return self.env['edu.retry.all.wizard']._open(self._name)

    def _retry_all_plan(self):
        self._retry_all_manager()
        failed = self.search([('state', 'in', ['failed', 'uncertain'])])
        eligible = self.browse()
        for job in failed:
            if job._retry_all_eligible():
                eligible |= job
        return failed, eligible

    def _retry_all_eligible(self):
        self.ensure_one()
        self.check_access_rights('read')
        self.check_access_rule('read')
        # Inspect private transport fields internally; never expose URLs/tokens
        # to the manager's client or broaden record visibility.
        self = self.sudo()
        config = self.env.ref('edu_video.config_default').sudo()
        if (self.state != 'failed' or self.session_id.week_locked or self.session_id.state == 'cancel'
                or self.video_url or self.channel_id and self.channel_id != config.channel_id
                or self.upload_url and self._cache_is_expired()):
            return False
        try:
            target = self._recording_target()
            return not target.youtube_url and parse_drive_url(target.google_drive_url)[0] == self.file_id
        except UserError:
            return False

    def _retry_all_confirm(self):
        failed, eligible = self._retry_all_plan()
        count = 0
        for job in eligible:
            try:
                with self.env.cr.savepoint():
                    job._action_lock()
                    # Recheck after the lock; a worker/user may have changed the row.
                    job.invalidate_recordset()
                    if not job._retry_all_eligible():
                        continue
                    job.sudo().action_retry()
                    count += 1
            except (UserError, OSError):
                continue
        return count, len(failed) - count


class RetryAllWizard(models.TransientModel):
    _name = 'edu.retry.all.wizard'
    _description = 'Xác nhận Retry All'

    target_model = fields.Selection([('edu.video.job', 'YouTube')], required=True,
                                    default='edu.video.job', readonly=True)
    failed_count = fields.Integer('Tổng ca lỗi', compute='_compute_counts')
    eligible_count = fields.Integer('Có thể thử lại', compute='_compute_counts')
    skipped_count = fields.Integer('Cần kiểm tra riêng', compute='_compute_counts')

    def _target(self):
        self.ensure_one()
        # Selection validation prevents arbitrary model dispatch from RPC.
        self._fields['target_model'].convert_to_cache(self.target_model, self)
        return self.env[self.target_model]

    @api.depends('target_model')
    def _compute_counts(self):
        for wizard in self:
            failed, eligible = wizard._target()._retry_all_plan()
            wizard.failed_count = len(failed)
            wizard.eligible_count = len(eligible)
            wizard.skipped_count = len(failed) - len(eligible)

    @api.model
    def _open(self, target_model):
        wizard = self.create({'target_model': target_model})
        return {'type': 'ir.actions.act_window', 'name': 'Retry All',
                'res_model': self._name, 'res_id': wizard.id, 'view_mode': 'form', 'target': 'new'}

    def action_confirm(self):
        count, skipped = self._target()._retry_all_confirm()
        return {'type': 'ir.actions.client', 'tag': 'display_notification', 'params': {
            'title': 'Retry All', 'message': 'Đã xếp hàng %s ca; bỏ qua %s ca cần kiểm tra riêng.' % (count, skipped),
            'type': 'success' if count else 'warning', 'sticky': True,
            'next': {'type': 'ir.actions.client', 'tag': 'reload'}}}

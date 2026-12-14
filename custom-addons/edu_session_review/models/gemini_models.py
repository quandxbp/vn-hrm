"""Explicit, metadata-only Gemini model discovery for the configuration form."""
import re
import time

import requests

from odoo import api, fields, models
from odoo.exceptions import UserError

from .review import API


class ReviewModelCatalog(models.Model):
    _inherit = 'edu.video.config'

    # Keep review_model as Char: existing reports and integrations keep their IDs.
    review_model_catalog = fields.Json(readonly=True, copy=False)
    review_models_updated_at = fields.Datetime('Cập nhật danh sách lúc', readonly=True, copy=False)
    review_model_choice = fields.Selection(
        selection='_review_model_choices', string='Model Gemini',
        compute='_compute_review_model_picker', inverse='_inverse_review_model_choice')
    review_models_status = fields.Char(compute='_compute_review_model_picker')
    review_model_missing = fields.Boolean(compute='_compute_review_model_picker')

    @api.model
    def _review_model_choices(self):
        # fields_get runs on an empty recordset. Never do discovery during rendering.
        options = {}
        current = set()
        for config in self.sudo().search([]):
            for item in config.review_model_catalog or []:
                options[item['id']] = '%s · %s' % (item['label'], item['id'])
            if config.review_model:
                current.add(config.review_model)
        for model in current - options.keys():
            options[model] = '%s · đang cấu hình, chưa được danh sách xác nhận' % model
        return sorted(options.items(), key=lambda option: option[1].casefold())

    @api.depends('review_model', 'review_model_catalog', 'review_models_updated_at')
    def _compute_review_model_picker(self):
        for config in self:
            catalog = config.review_model_catalog or []
            config.review_model_choice = config.review_model
            config.review_models_status = (
                '%s model từ Google. Danh sách không xác nhận hạn mức miễn phí hoặc khả năng phân tích video.' % len(catalog)
                if config.review_models_updated_at else
                'Chưa lấy danh sách từ Google. Lưu API key rồi bấm Cập nhật danh sách model.')
            config.review_model_missing = bool(config.review_models_updated_at and
                config.review_model not in {item['id'] for item in catalog})

    def _inverse_review_model_choice(self):
        for config in self:
            config._admin()
            if config.review_model_choice:
                config.review_model = config.review_model_choice

    def write(self, vals):
        if 'review_api_key' in vals:
            # A catalog obtained with a different key must not appear as current.
            vals = dict(vals, review_model_catalog=False, review_models_updated_at=False)
        return super().write(vals)

    def _fetch_review_models(self):
        """Return a complete catalog or fail without altering the cached list."""
        catalog, seen_tokens = {}, set()
        params = {'pageSize': 1000}
        deadline = time.monotonic() + 60
        for _page in range(10):
            if time.monotonic() >= deadline:
                raise UserError('Google trả danh sách quá chậm. Danh sách cũ được giữ nguyên; hãy thử lại sau.')
            try:
                with requests.get(API + '/v1beta/models', params=params,
                        headers={'x-goog-api-key': self.sudo().review_api_key},
                        timeout=(5, 20), allow_redirects=False) as response:
                    if response.status_code != 200:
                        raise UserError('Chưa lấy được danh sách Gemini (HTTP %s). Kiểm tra key/quyền dự án hoặc thử lại sau. Danh sách cũ được giữ nguyên.' % response.status_code)
                    data = response.json()
            except (requests.RequestException, ValueError):
                # Never expose a request URL, key, or Google's raw response.
                raise UserError('Không đọc được danh sách model từ Google. Danh sách cũ được giữ nguyên; hãy thử lại sau.') from None
            if not isinstance(data, dict) or not isinstance(data.get('models'), list):
                raise UserError('Danh sách model Google trả về chưa hợp lệ. Danh sách cũ được giữ nguyên.')
            for item in data['models']:
                if not isinstance(item, dict):
                    continue
                name = item.get('name')
                methods = item.get('supportedGenerationMethods')
                if (not isinstance(name, str) or not re.fullmatch(r'models/gemini-[A-Za-z0-9_.-]{1,92}', name)
                        or not isinstance(methods, list) or 'generateContent' not in methods):
                    continue
                model = name.removeprefix('models/')
                # These specialized endpoints do not serve our video-to-text report.
                if any(marker in model.lower() for marker in (
                        '-image', '-tts', '-audio', '-embedding', '-robotics', '-computer-use', 'deep-research')):
                    continue
                label = item.get('displayName')
                catalog[model] = {'id': model, 'label': label[:128] if isinstance(label, str) and label.strip() else model}
            token = data.get('nextPageToken')
            if not token:
                break
            if not isinstance(token, str) or len(token) > 4096 or token in seen_tokens:
                raise UserError('Phân trang danh sách Google chưa hợp lệ. Danh sách cũ được giữ nguyên.')
            seen_tokens.add(token)
            params = {'pageSize': 1000, 'pageToken': token}
        else:
            raise UserError('Danh sách Google vượt giới hạn phân trang. Danh sách cũ được giữ nguyên.')
        if not catalog:
            raise UserError('Google chưa liệt kê model Gemini generateContent phù hợp cho nhận xét. Danh sách cũ được giữ nguyên.')
        return sorted(catalog.values(), key=lambda item: (item['label'].casefold(), item['id']))

    def action_refresh_review_models(self):
        self._admin()
        neutralized = self.env['ir.config_parameter'].sudo().get_param('database.is_neutralized')
        if str(neutralized).lower() in ('true', '1', 'yes'):
            raise UserError('Bản dev đã tắt kết nối API thật. Không lấy danh sách model trên database neutralized.')
        if not self.sudo().review_api_key:
            raise UserError('Hãy nhập và lưu API key Gemini trước.')
        catalog = self._fetch_review_models()
        self.write({'review_model_catalog': catalog, 'review_models_updated_at': fields.Datetime.now()})
        # Reload fields_get so the browser sees the new Selection options.
        return {'type': 'ir.actions.client', 'tag': 'reload'}

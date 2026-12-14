import re
from urllib.parse import urlsplit

from odoo import api, fields, models
from odoo.exceptions import ValidationError


class Event(models.Model):
    _inherit = 'edu.landing.activity.event'

    slug = fields.Char('Đường dẫn', copy=False, index=True)
    english_name = fields.Char('Tên tiếng Anh')
    venue = fields.Char('Địa điểm')
    summary = fields.Text('Giới thiệu ngắn')
    story = fields.Html('Bài viết', sanitize=True)
    album_url = fields.Char('Album Google Photos')
    published = fields.Boolean('Xuất bản sự kiện', copy=False)
    featured = fields.Boolean('Nổi bật trên trang chủ', copy=False,
        help='Nếu có nhiều sự kiện nổi bật, trang chủ chọn sự kiện mới nhất.')
    downloadable = fields.Boolean('Hiện nút tải ảnh', default=True)
    website_id = fields.Many2one('website', string='Website')
    video_ids = fields.One2many('edu.landing.event.video', 'event_id', string='Video')

    _sql_constraints = [('slug_unique', 'unique(slug)', 'Đường dẫn sự kiện đã tồn tại.')]

    @api.constrains('slug', 'published', 'album_url', 'date')
    def _validate_public_event(self):
        for event in self:
            if event.published and not (event.slug and event.date):
                raise ValidationError('Cần điền ngày và đường dẫn trước khi xuất bản.')
            if event.slug and not re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*', event.slug):
                raise ValidationError('Đường dẫn chỉ dùng chữ thường không dấu, số và dấu gạch ngang.')
            if event.album_url:
                url = urlsplit(event.album_url)
                if url.scheme != 'https' or url.netloc not in ('photos.google.com', 'photos.app.goo.gl'):
                    raise ValidationError('Hãy nhập liên kết chia sẻ Google Photos.')

    def _gallery(self, website, photo_id=None, limit=None):
        self.ensure_one()
        domain = [
            ('event_id', '=', self.id), ('in_gallery', '=', True),
            ('website_id', 'in', [False, website.id]),
        ]
        if photo_id is not None:
            domain.append(('id', '=', photo_id))
        return self.env['edu.landing.activity'].search(domain, limit=limit)

    def _cover(self, website):
        self.ensure_one()
        return self._gallery(website, limit=1)

    def action_view_event(self):
        self.ensure_one()
        return {'type': 'ir.actions.act_url', 'target': 'new', 'url': '/su-kien/' + self.slug}


class EventPhoto(models.Model):
    _inherit = 'edu.landing.activity'

    in_gallery = fields.Boolean('Hiện trong album công khai', default=False)
    gallery_thumb = fields.Image(related='image_1920', max_width=640, max_height=640, store=True)


class EventVideo(models.Model):
    _name = 'edu.landing.event.video'
    _description = 'Video sự kiện'
    _order = 'sequence, id'

    event_id = fields.Many2one('edu.landing.activity.event', required=True, ondelete='cascade')
    name = fields.Char('Tiêu đề', required=True)
    sequence = fields.Integer('Thứ tự', default=10)
    provider = fields.Selection([('youtube', 'YouTube'), ('drive', 'Google Drive')],
                                required=True, default='youtube', string='Nguồn')
    video_key = fields.Char('ID video', required=True)
    poster_id = fields.Many2one('edu.landing.activity', string='Ảnh đại diện', ondelete='set null')

    @api.constrains('provider', 'video_key')
    def _validate_video(self):
        for video in self:
            size = '{11}' if video.provider == 'youtube' else '{15,100}'
            if not re.fullmatch('[A-Za-z0-9_-]' + size, video.video_key):
                raise ValidationError('Hãy nhập đúng ID video, không nhập cả đường dẫn.')

    def _player(self):
        self.ensure_one()
        if self.provider == 'youtube':
            return 'https://www.youtube-nocookie.com/embed/' + self.video_key + '?autoplay=1'
        return 'https://drive.google.com/file/d/' + self.video_key + '/preview'


class EventWebsite(models.Model):
    _inherit = 'website'

    def _landing_events(self, slug=None, featured=False, limit=None):
        self.ensure_one()
        # Events also contain internal notes. Never grant visitors direct model access.
        domain = [('active', '=', True), ('published', '=', True),
                  ('website_id', 'in', [False, self.id])]
        if slug is not None:
            domain.append(('slug', '=', slug))
        if featured:
            domain.append(('featured', '=', True))
        return self.env['edu.landing.activity.event'].sudo().search(domain, limit=limit)

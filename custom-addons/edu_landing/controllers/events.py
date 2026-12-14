import json

from odoo import http
from odoo.http import request


class LandingEvents(http.Controller):
    @http.route('/su-kien', type='http', auth='public', website=True)
    def index(self):
        return request.render('edu_landing.event_index', {
            'events': request.website._landing_events(),
        })

    @http.route('/su-kien/<string:slug>', type='http', auth='public', website=True, sitemap=False)
    def detail(self, slug):
        event = request.website._landing_events(slug=slug, limit=1)
        if not event:
            return request.not_found()
        photos = event._gallery(request.website)
        batch_size = 20
        return request.render('edu_landing.event_detail', {
            'event': event, 'photos': photos, 'batch_size': batch_size,
            'more_photos': json.dumps([
                (photo.id, photo.alt_text or photo.name, photo.caption or '')
                for photo in photos[batch_size:]
            ], ensure_ascii=False),
            'events': request.website._landing_events(limit=4).filtered(lambda other: other != event)[:3],
        })

    @http.route('/su-kien/<string:slug>/anh/<int:photo_id>/<string:size>',
                type='http', auth='public', website=True, sitemap=False)
    def photo(self, slug, photo_id, size):
        event = request.website._landing_events(slug=slug, limit=1)
        if not event or size not in ('small', 'full', 'download') or (size == 'download' and not event.downloadable):
            return request.not_found()
        photo = event._gallery(request.website, photo_id=photo_id)
        if not photo:
            return request.not_found()
        field = 'gallery_thumb' if size == 'small' else 'image_1920'
        stream = request.env['ir.binary'].sudo()._get_stream_from(photo, field)
        stream.download_name = '%s-%s.%s' % (slug, photo_id, stream.mimetype.split('/')[-1])
        return stream.get_response(as_attachment=size == 'download', max_age=300)

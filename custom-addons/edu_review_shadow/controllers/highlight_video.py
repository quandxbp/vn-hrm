from odoo import http
from odoo.exceptions import UserError
from odoo.http import content_disposition, request

from ..models.shadow import ShadowError

BLOCK = 256 * 1024


class HighlightVideo(http.Controller):
    @http.route('/edu-highlight/clip/<int:clip_id>', type='http', auth='user', methods=['GET'], sitemap=False)
    def download(self, clip_id, **_kwargs):
        """Managers only. The worker stays on the internal network: Odoo passes the file through, no copy kept."""
        if not request.env.user.has_group('edu_gvnn.group_edu_manager'):
            raise request.not_found()
        clip = request.env['edu.session.clip'].search([('id', '=', clip_id)])
        if not clip:
            raise request.not_found()
        try:
            answer = clip._open_file(request.httprequest.headers.get('Range'))
        except (UserError, ShadowError):
            return self._message(502, 'Kim Worker tạm thời không phản hồi. Hãy thử tải lại sau.')
        if answer is None:
            return self._message(404, 'Clip đã hết hạn hoặc không còn trên Kim Worker. Hãy tạo lại video highlight.')

        def stream():
            try:
                yield from answer.iter_content(BLOCK)
            finally:
                answer.close()

        headers = [('Content-Type', 'video/mp4'), ('Content-Disposition', content_disposition(clip._file_name())),
                   ('Cache-Control', 'private, no-store'), ('X-Content-Type-Options', 'nosniff')]
        headers += [(name, answer.headers[name]) for name in ('Content-Length', 'Content-Range', 'Accept-Ranges')
                    if name in answer.headers]
        return request.make_response(stream(), headers=headers, status=answer.status_code)

    @staticmethod
    def _message(status, text):
        return request.make_response(text, status=status, headers=[('Content-Type', 'text/plain; charset=utf-8')])

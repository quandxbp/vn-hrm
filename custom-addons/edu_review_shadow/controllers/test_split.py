from odoo import http
from odoo.exceptions import AccessError, UserError
from odoo.http import request

from ..models.shadow import ShadowError
from .highlight_video import BLOCK, HighlightVideo


class TestSplitPreview(http.Controller):
    @http.route('/edu-test-split/preview/<int:session_id>/<int:part>', type='http', auth='user', methods=['GET'],
                sitemap=False)
    def preview(self, session_id, part, **_kwargs):
        """Managers only, for the editor's video player. Range requests pass through so seeking stays quick."""
        session = request.env['edu.session'].search([('id', '=', session_id)])
        if not session:
            raise request.not_found()
        try:
            session._check_test_split_access()
        except (AccessError, UserError):
            raise request.not_found()
        job = session._test_split_job()
        try:
            answer = job._open_preview(part, request.httprequest.headers.get('Range')) if job else None
        except (UserError, ShadowError):
            return HighlightVideo._message(502, 'Kim Worker tạm thời không phản hồi. Hãy tải lại trang sau.')
        if answer is None:
            return HighlightVideo._message(404, 'Bản xem trước đã hết hạn. Hãy tạo lại trong trình tách bài.')

        def stream():
            try:
                yield from answer.iter_content(BLOCK)
            finally:
                answer.close()

        headers = [('Content-Type', 'video/mp4'), ('Cache-Control', 'private, no-store'),
                   ('X-Content-Type-Options', 'nosniff')]
        headers += [(name, answer.headers[name]) for name in ('Content-Length', 'Content-Range', 'Accept-Ranges')
                    if name in answer.headers]
        return request.make_response(stream(), headers=headers, status=answer.status_code)

    @http.route('/edu-test-split/cut/<int:video_id>', type='http', auth='user', methods=['GET'], sitemap=False)
    def cut(self, video_id, **_kwargs):
        """One student's cut, for giáo vụ to watch before publishing. Managers only; Range passes through."""
        if not request.env.user.has_group('edu_gvnn.group_edu_manager'):
            raise request.not_found()
        video = request.env['edu.session.test.video'].search([('id', '=', video_id)])
        if not video:
            raise request.not_found()
        try:
            video.session_id._check_test_split_access()
        except (AccessError, UserError):
            raise request.not_found()
        try:
            answer = video.sudo()._open_cut(request.httprequest.headers.get('Range'))
        except (UserError, ShadowError):
            return HighlightVideo._message(502, 'Kim Worker tạm thời không phản hồi. Hãy tải lại trang sau.')
        if answer is None:
            return HighlightVideo._message(404, 'Bản cắt đã hết hạn hoặc không còn trên Kim Worker.')

        def stream():
            try:
                yield from answer.iter_content(BLOCK)
            finally:
                answer.close()

        headers = [('Content-Type', 'video/mp4'), ('Cache-Control', 'private, no-store'),
                   ('X-Content-Type-Options', 'nosniff')]
        headers += [(name, answer.headers[name]) for name in ('Content-Length', 'Content-Range', 'Accept-Ranges')
                    if name in answer.headers]
        return request.make_response(stream(), headers=headers, status=answer.status_code)

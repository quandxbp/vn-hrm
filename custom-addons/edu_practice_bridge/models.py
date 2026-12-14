import hashlib
import hmac
import json
import os
import uuid

import requests

from odoo import fields, models
from odoo.exceptions import AccessError, UserError


def ref(value):
    key = os.environ['BRIDGE_KEY'].encode()
    return hmac.new(key, value.encode(), 'sha256').hexdigest()[:32]


def hub(method, path, body=None):
    url, key = os.getenv('HUB_URL'), os.getenv('HUB_KEY')
    if not url or not key:
        raise UserError('Chưa cấu hình Practice Hub.')
    try:
        res = requests.request(method, url + '/api/practice/v1' + path,
                               headers={'Authorization': 'Bearer ' + key},
                               json=body, timeout=5, allow_redirects=False)
        if res.status_code != 200:
            raise UserError('Hub từ chối yêu cầu (%s). Hãy kiểm tra trạng thái phòng.' % res.status_code)
        return res.json()
    except (requests.RequestException, ValueError):
        raise UserError('Chưa nhận xác nhận từ Hub. Kiểm tra trạng thái trước khi thử lại.')


class SchoolClass(models.Model):
    _inherit = 'edu.class'

    practice_ref = fields.Char(copy=False, readonly=True, index=True)
    practice_revision = fields.Integer(copy=False, readonly=True)
    practice_open = fields.Boolean(copy=False, readonly=True)
    practice_url = fields.Char(copy=False, readonly=True)
    _sql_constraints = [('practice_unique', 'unique(practice_ref)', 'Trùng phòng.')]

    def _staff(self):
        self.ensure_one()
        if not self.env.user.has_group('edu_gvnn.group_edu_staff'):
            raise AccessError('Chỉ Giáo vụ được quản lý phòng.')
        self.check_access_rights('write')
        self.check_access_rule('write')
        self.env.cr.execute('SELECT id FROM edu_class WHERE id=%s FOR UPDATE', (self.id,))

    def write(self, vals):
        if not self.env.su and any(k.startswith('practice_') for k in vals):
            raise AccessError('Hãy dùng thao tác phòng học.')
        return super().write(vals)

    def _class_ref(self):
        return ref('class:%s' % self.id)

    def _roster(self):
        members = {}
        rows = []
        for student in self.student_ids.sorted('id'):
            if not student.active or student.state != 'studying':
                continue
            sid = ref('%s:%s' % (self.practice_ref, student.id))
            members[sid] = student
            rows.append(dict(student_ref=sid, name_vi=student.name_vi,
                             name_en=student.name_en or '', tag=sid[:4].upper()))
        version = hashlib.sha256(json.dumps([self.practice_revision, rows]).encode()).hexdigest()
        return dict(class_ref=self._class_ref(), roster_revision=int(version[:7], 16),
                    students=rows), members

    def _configure(self, enabled):
        self._staff()
        if enabled and not self.active:
            raise UserError('Lớp đã lưu trữ.')
        room = self.practice_ref or ref('room:%s' % self.id)
        revision = self.practice_revision + 1
        link = os.environ.get('HUB_PUBLIC', '').rstrip('/') + '/class/' + room
        settings = dict(class_ref=self._class_ref(), revision=revision,
                        enabled=enabled, programs=['lop-6'])
        hub('PUT', '/rooms/' + room, settings)
        self.sudo().write(dict(practice_ref=room, practice_revision=revision,
                               practice_open=enabled, practice_url=link))
        return {'type': 'ir.actions.client', 'tag': 'reload'}

    def action_practice_open(self):
        return self._configure(True)

    def action_practice_close(self):
        return self._configure(False)

    def action_practice_password(self):
        self._staff()
        if not self.practice_open or not self.active:
            raise UserError('Hãy mở phòng trước.')
        path = '/rooms/' + self.practice_ref
        version = hub('GET', path)['password_version']
        operation = uuid.uuid4().hex
        try:
            data = hub('POST', path + '/rotate-password',
                       dict(request_id=operation, password_version=version))
        except UserError:
            receipt = hub('GET', path + '/password-operations/' + operation)
            if receipt.get('applied'):
                raise UserError('Đã đổi nhưng không nhận được mã. Hãy cấp lại mã mới.')
            raise
        return {'type': 'ir.actions.client', 'tag': 'display_notification',
                'params': {'title': 'Mật khẩu mới • chỉ hiện một lần',
                           'message': data['password'], 'sticky': True, 'type': 'success'}}


class Student(models.Model):
    _inherit = 'edu.student'

    practice_attempts = fields.One2many('edu.practice.result', 'student_id', readonly=True,
                                        domain=[('status', '!=', 'withdrawn')])


class Result(models.Model):
    _name = 'edu.practice.result'
    _description = 'Kết quả tự luyện'
    _order = 'submitted_at desc, id desc'
    _rec_name = 'activity'

    student_id = fields.Many2one('edu.student', required=True, ondelete='restrict', index=True)
    class_id = fields.Many2one('edu.class', required=True, ondelete='restrict')
    attempt_ref = fields.Char(required=True)
    revision = fields.Integer(required=True)
    status = fields.Char(required=True)
    activity = fields.Char(required=True)
    grade = fields.Char(required=True)
    completion = fields.Char(required=True)
    submitted_at = fields.Datetime(required=True)
    _sql_constraints = [('attempt_uniq', 'unique(attempt_ref)', 'Trùng lượt làm.')]


class Receipt(models.Model):
    _name = 'edu.practice.receipt'
    _description = 'Biên nhận Practice nội bộ'

    event_id = fields.Char(required=True)
    result_id = fields.Many2one('edu.practice.result', required=True)
    payload = fields.Json(required=True)
    _sql_constraints = [('event_uniq', 'unique(event_id)', 'Trùng biên nhận.')]

import hmac
import json
import math
import os
import re
from datetime import datetime, timezone

from odoo import http
from odoo.http import request

ROOT = '/api/practice/v1'
ROUTE = dict(type='http', auth='public', csrf=False, save_session=False)
ID = re.compile(r'[a-zA-Z0-9_-]{1,96}')


def reply(data, status=200):
    return request.make_json_response(data, status=status, headers=[('Cache-Control', 'no-store')])


def authorized():
    token = os.environ.get('BRIDGE_KEY')
    actual = request.httprequest.headers.get('Authorization', '')
    return token and hmac.compare_digest(actual.encode(), ('Bearer ' + token).encode())


def receipt_data(row):
    return dict(event_id=row.event_id, attempt_ref=row.result_id.attempt_ref,
                revision=row.payload['revision'], current_revision=row.result_id.revision,
                status=row.result_id.status)


def room_by_ref(key):
    return request.env['edu.class'].sudo().search([('practice_ref', '=', key)], limit=1)


def score_fields(e):
    if e['program_ref'] != 'lop-6' or e['identity_assurance'] != 'self_selected':
        raise ValueError()
    complete = {'complete': 'Đủ câu', 'incomplete': 'Chưa đủ câu', 'unknown': 'Chưa rõ'}[e['completion']]
    points, total = e['score'], e['max_score']
    if points is None and total is None:
        grade = 'Không chấm'
    elif all(type(v) in (int, float) and math.isfinite(v) for v in (points, total)) and 0 <= points <= total and total > 0:
        grade = '%s/%s' % (points, total)
    else:
        raise ValueError()
    date = datetime.fromisoformat(e['submitted_at'].replace('Z', '+00:00'))
    if not date.tzinfo:
        raise ValueError()
    if not all(isinstance(v, str) and 0 < len(v) <= 150 for v in (e['program_name'], e['activity_name'])):
        raise ValueError()
    return dict(grade=grade, completion=complete,
                activity=e['program_name'] + ' · ' + e['activity_name'],
                submitted_at=date.astimezone(timezone.utc).replace(tzinfo=None, microsecond=0))


class Practice(http.Controller):
    @http.route(ROOT + '/rooms/<string:room_ref>/roster', methods=['GET'], **ROUTE)
    def roster(self, room_ref):
        if not authorized():
            return reply({}, 403)
        room = room_by_ref(room_ref)
        if not room or not room.practice_open:
            return reply({}, 404)
        return reply(room._roster()[0])

    @http.route(ROOT + '/results/<string:attempt>/receipt', methods=['GET'], **ROUTE)
    def receipt(self, attempt, event_id=None, **kw):
        if not authorized():
            return reply({}, 403)
        row = request.env['edu.practice.receipt'].sudo().search([
            ('event_id', '=', event_id), ('result_id.attempt_ref', '=', attempt)], limit=1)
        return reply(receipt_data(row)) if row else reply({}, 404)

    @http.route(ROOT + '/results', methods=['POST'], **ROUTE)
    def post(self, **kw):
        if not authorized():
            return reply({}, 403)
        if not 0 < (request.httprequest.content_length or 0) <= 16384:
            return reply({}, 413)
        try:
            e = json.loads(request.httprequest.get_data())
            if e['schema_version'] != '1.0' or type(e['revision']) is not int:
                raise ValueError()
            for key in ('attempt_ref', 'event_id', 'class_ref', 'room_ref', 'student_ref'):
                if not ID.fullmatch(e[key]):
                    raise ValueError()
            if e['status'] not in ('published', 'corrected', 'withdrawn') or not e['published_at']:
                raise ValueError()
            vals = {} if e['status'] == 'withdrawn' else score_fields(e)
        except (TypeError, ValueError, KeyError, OverflowError, AttributeError):
            return reply({}, 422)
        cr = request.env.cr
        for lock in ('attempt:' + e['attempt_ref'], 'event:' + e['event_id']):
            cr.execute('SELECT pg_try_advisory_xact_lock(hashtext(%s))', (lock,))
            if not cr.fetchone()[0]:
                return reply({}, 503)
        Receipts = request.env['edu.practice.receipt'].sudo()
        old = Receipts.search([('event_id', '=', e['event_id'])], limit=1)
        if old:
            return reply(receipt_data(old)) if old.payload == e else reply({}, 409)
        Results = request.env['edu.practice.result'].sudo()
        result = Results.search([('attempt_ref', '=', e['attempt_ref'])], limit=1)
        expected = result.revision + 1 if result else 1
        if (e['revision'] != expected or (e['status'] == 'published') == bool(result)
                or (result and result.status == 'withdrawn')):
            return reply(dict(expected=expected), 409)
        vals.update(revision=expected, status=e['status'])
        if result:
            first = Receipts.search([('result_id', '=', result.id)], order='id', limit=1).payload
            if any(first[k] != e[k] for k in ('class_ref', 'student_ref', 'room_ref')):
                return reply({}, 409)
            result.write(vals)
        else:
            room = room_by_ref(e['room_ref'])
            if not room or not room.practice_open or room._class_ref() != e['class_ref']:
                return reply({}, 403)
            roster, members = room._roster()
            if e['student_ref'] not in members or e.get('roster_revision') != roster['roster_revision']:
                return reply({'error': 'roster_changed'}, 409)
            result = Results.create(dict(vals, attempt_ref=e['attempt_ref'],
                                         class_id=room.id, student_id=members[e['student_ref']].id))
        row = Receipts.create(dict(event_id=e['event_id'], result_id=result.id, payload=e))
        return reply(receipt_data(row))

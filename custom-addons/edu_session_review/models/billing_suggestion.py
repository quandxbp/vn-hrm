import math

from odoo import api, fields, models
from odoo.tools.float_utils import float_round
from odoo.addons.edu_gvnn.tools import BILLING_UNIT_AMOUNT

from .report import clock


STAFF = 'edu_gvnn.group_edu_staff'
MANAGER = 'edu_gvnn.group_edu_manager'


class SessionAiBillingSuggestion(models.Model):
    _inherit = 'edu.session'

    ai_billing_ready = fields.Boolean(compute='_compute_ai_billing', compute_sudo=True, groups=STAFF)
    ai_billing_has_review = fields.Boolean(compute='_compute_ai_billing', compute_sudo=True, groups=STAFF)
    ai_billing_reduced = fields.Boolean(compute='_compute_ai_billing', compute_sudo=True, groups=STAFF)
    ai_billing_note = fields.Char(compute='_compute_ai_billing', compute_sudo=True, groups=STAFF)
    ai_billing_student_hours = fields.Float('Giờ học viên gợi ý',
        compute='_compute_ai_billing', compute_sudo=True, groups=STAFF)
    ai_billing_teacher_hours = fields.Float('Giờ giáo viên gợi ý',
        compute='_compute_ai_billing', compute_sudo=True, groups=STAFF)
    ai_billing_student_amount = fields.Monetary('Học phí gợi ý mỗi học viên có mặt',
        compute='_compute_ai_billing', compute_sudo=True, groups=MANAGER)
    ai_billing_teacher_amount = fields.Monetary('Tiền giáo viên gợi ý',
        compute='_compute_ai_billing', compute_sudo=True, groups=MANAGER)
    ai_billing_student_reduction = fields.Monetary('Giảm học phí so với ban đầu',
        compute='_compute_ai_billing', compute_sudo=True, groups=MANAGER)
    ai_billing_teacher_reduction = fields.Monetary('Giảm tiền giáo viên so với ban đầu',
        compute='_compute_ai_billing', compute_sudo=True, groups=MANAGER)
    ai_billing_teacher_rate_missing = fields.Boolean(compute='_compute_ai_billing', compute_sudo=True, groups=MANAGER)

    @api.depends('ai_review_id', 'ai_review_id.state', 'ai_review_id.source_current',
                 'ai_review_id.sufficient_data', 'ai_review_id.teaching_minutes',
                 'ai_review_id.teaching_duration_warning', 'time_start', 'time_end',
                 'student_hours_base', 'teacher_hours_base', 'teacher_rate', 'state',
                 'session_type', 'attendee_ids.present', 'pay_teacher_when_absent')
    def _compute_ai_billing(self):
        # Expose only the derived duration/factors to staff, not the private AI report
        # or teacher rate. All monetary outputs remain manager-only fields.
        for session in self:
            session.ai_billing_ready = False
            session.ai_billing_has_review = bool(session.ai_review_id)
            session.ai_billing_reduced = False
            session.ai_billing_teacher_rate_missing = False
            for name in ('student_hours', 'teacher_hours', 'student_amount', 'teacher_amount',
                         'student_reduction', 'teacher_reduction'):
                session['ai_billing_' + name] = 0
            review = session.ai_review_id
            if not review or review.state != 'done':
                session.ai_billing_note = 'Chưa có nhận xét AI hoàn tất để gợi ý.'
                continue
            if not review.source_current:
                session.ai_billing_note = 'Nhận xét AI không còn khớp buổi học; chưa thể gợi ý.'
                continue
            if not review.sufficient_data or not math.isfinite(review.teaching_minutes) or review.teaching_minutes < 0:
                session.ai_billing_note = 'Nhận xét AI chưa đủ dữ liệu thời lượng để gợi ý.'
                continue
            planned = ((session.time_end - session.time_start) % 24) * 60
            if not any(abs(planned - duration) < .001 for duration in (30, 60)):
                session.ai_billing_note = 'Chỉ gợi ý cho tiết theo lịch 30 hoặc 60 phút.'
                continue
            seconds = round(review.teaching_minutes * 60)
            reduced = bool(review.teaching_duration_warning)
            ratio = min(1, seconds / (planned * 60)) if reduced else 1
            def suggested_factor(base):
                if not reduced:
                    return base
                # Keep a 0.1 step without suggesting more than the original plan,
                # even when historical base factors are not multiples of 0.1.
                cap = float_round(base, precision_rounding=.1, rounding_method='DOWN')
                return round(min(cap, float_round(base * ratio, precision_rounding=.1)), 1)

            student_factor = suggested_factor(session.student_hours_base)
            teacher_factor = suggested_factor(session.teacher_hours_base)
            present = any(session.attendee_ids.mapped('present'))
            student_eligible = session.state == 'done' and session.session_type == 'lesson' and present
            teacher_eligible = (
                (session.pay_teacher_when_absent and session.session_type == 'lesson') or
                (session.state == 'done' and (session.session_type == 'testing' or present)))
            student_base = session.student_hours_base * BILLING_UNIT_AMOUNT if student_eligible else 0
            teacher_base = session.teacher_hours_base * session.teacher_rate if teacher_eligible else 0
            student_amount = float_round(student_factor * BILLING_UNIT_AMOUNT if student_eligible else 0, precision_digits=2)
            teacher_amount = float_round(teacher_factor * session.teacher_rate if teacher_eligible else 0, precision_digits=2)
            session.ai_billing_ready = True
            session.ai_billing_reduced = reduced
            session.ai_billing_note = 'AI: %s / lịch %s phút · %s' % (
                clock(seconds), round(planned), 'Giảm theo tỷ lệ' if reduced else 'Đủ ngưỡng, giữ hệ số ban đầu')
            session.ai_billing_student_hours = student_factor
            session.ai_billing_teacher_hours = teacher_factor
            session.ai_billing_student_amount = student_amount
            session.ai_billing_teacher_amount = teacher_amount
            session.ai_billing_student_reduction = float_round(max(0, student_base - student_amount), precision_digits=2)
            session.ai_billing_teacher_reduction = float_round(max(0, teacher_base - teacher_amount), precision_digits=2)
            session.ai_billing_teacher_rate_missing = teacher_eligible and session.teacher_rate <= 0

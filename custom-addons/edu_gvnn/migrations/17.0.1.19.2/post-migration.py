import logging


_logger = logging.getLogger(__name__)


def migrate(cr, version):
    cr.execute("""
        UPDATE edu_student AS student
        SET is_online = TRUE
        WHERE student.is_online IS NOT TRUE
          AND EXISTS (
              SELECT 1
              FROM edu_session_attendee AS attendee
              JOIN edu_session AS session ON session.id = attendee.session_id
              WHERE attendee.student_id = student.id
                AND session.session_type = 'lesson'
          )
    """)
    _logger.info("Marked %d students with GVNN lessons as online", cr.rowcount)

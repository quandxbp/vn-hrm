import hashlib
import json
import logging
import subprocess
import sys
from pathlib import Path

from odoo import api, fields, models

_logger = logging.getLogger(__name__)


class TeacherReviewEnglish(models.Model):
    """Private cache, no public ACL. Access only after validating the teacher and lesson."""
    _name = 'edu.session.review.english'
    _description = 'English teacher review'

    review_id = fields.Many2one('edu.session.review', required=True, ondelete='cascade')
    signature = fields.Char(required=True)
    summary = fields.Text()
    score_details = fields.Text()
    _sql_constraints = [('one_translation', 'unique(review_id)', 'One translation per review.')]

    @api.model
    def _signature(self, review):
        return hashlib.sha256(json.dumps([review.summary or '', review.score_details or '']).encode()).hexdigest()

    @api.model
    def _for_teacher(self, review):
        cached = self.sudo().search([('review_id', '=', review.id)], limit=1)
        if cached and cached.signature == self._signature(review):
            return {'summary': cached.summary or '', 'score_details': cached.score_details or ''}
        return {'summary': 'The English translation is being prepared. Please check back later.',
                'score_details': ''}

    @api.model
    def _store(self, review, signature, pair):
        if review.state != 'done' or signature != self._signature(review):
            return
        summary, details = pair
        if not all(isinstance(t, str) for t in pair) or (review.summary and not summary.strip()) or (
                review.score_details and not details.strip()):
            raise ValueError('Incomplete English translation')
        values = dict(signature=signature, summary=summary, score_details=details)
        existing = self.search([('review_id', '=', review.id)], limit=1)
        if existing:
            existing.write(values)
        else:
            self.create(dict(values, review_id=review.id))

    @api.model
    def _cron_translate(self):
        neutralized = self.env['ir.config_parameter'].sudo().get_param('database.is_neutralized')
        if str(neutralized).lower() in ('true', '1', 'yes', 'on'):
            return
        self.env.cr.execute("""
            SELECT r.id FROM edu_session_review r
            LEFT JOIN edu_session_review_english e ON e.review_id = r.id
            WHERE r.state = 'done' AND (e.id IS NULL OR r.write_date > e.write_date)
            ORDER BY e.id IS NULL DESC, r.id DESC
        """)
        reviews = self.env['edu.session.review'].browse([row[0] for row in self.env.cr.fetchall()])
        if not reviews:
            return
        cache = {c.review_id.id: c for c in self.search([('review_id', 'in', reviews.ids)])}
        batch = []
        for review in reviews:
            key = self._signature(review)
            if review.id in cache and cache[review.id].signature == key:
                continue
            batch.append((review, key))
            if len(batch) == 3:
                break
        if not batch:
            return
        script = Path(__file__).resolve().parents[1] / 'tools' / 'translate_review.py'
        texts = [t for review, key in batch for t in (review.summary or '', review.score_details or '')]
        try:
            process = subprocess.run(
                [sys.executable, '-I', str(script)], input=json.dumps(texts), text=True,
                capture_output=True, timeout=75, check=True,
                env={'OPENBLAS_NUM_THREADS': '1', 'OMP_NUM_THREADS': '1', 'LANG': 'C.UTF-8'})
            output = json.loads(process.stdout)
            if len(output) != len(texts):
                raise ValueError('Invalid translation count')
        except (OSError, subprocess.SubprocessError, ValueError) as exc:
            _logger.error('Offline teacher translation failed (%s), retry next run', type(exc).__name__)
            return
        for i, (review, key) in enumerate(batch):
            self._store(review, key, output[2*i:2*i+2])

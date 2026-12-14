def migrate(cr, version):
    # Preserve the meaning of older one-price records when adding the second tariff.
    cr.execute('ALTER TABLE edu_teacher_rate ADD COLUMN IF NOT EXISTS rate_pair double precision')
    cr.execute('UPDATE edu_teacher_rate SET rate_pair=rate WHERE rate_pair IS NULL')

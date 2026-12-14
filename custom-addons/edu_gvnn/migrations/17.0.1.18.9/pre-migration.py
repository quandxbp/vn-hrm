def migrate(cr, version):
    cr.execute('ALTER TABLE edu_teacher_rate ADD COLUMN IF NOT EXISTS rate_testing double precision')
    cr.execute('UPDATE edu_teacher_rate SET rate_testing=rate_pair WHERE rate_testing IS NULL')

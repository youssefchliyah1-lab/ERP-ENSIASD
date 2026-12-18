def migrate(cr, version):
    # The former uniqueness only allowed one attempt over the whole curriculum.
    # Historical rows retain control/exam values; enrollment is optional for these rows.
    cr.execute("ALTER TABLE school_grade DROP CONSTRAINT IF EXISTS school_grade_pair_unique")

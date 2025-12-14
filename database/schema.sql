-- Education Database Schema for DuckDB

-- Schools Demographics Table
CREATE TABLE IF NOT EXISTS schools_demographics (
    school_id VARCHAR PRIMARY KEY,
    school_name VARCHAR,
    county VARCHAR,
    district VARCHAR,
    total_students INTEGER,
    low_income_percentage DECIMAL(5,2),
    class_size_avg DECIMAL(4,1),
    has_stem_program BOOLEAN,
    stem_program_rating INTEGER
);

-- Schools Funding Table
CREATE TABLE IF NOT EXISTS schools_funding (
    school_id VARCHAR PRIMARY KEY,
    per_pupil_funding DECIMAL(10,2),
    per_pupil_tech_spending DECIMAL(8,2),
    total_funding DECIMAL(12,2),
    federal_funding DECIMAL(12,2),
    state_funding DECIMAL(12,2),
    FOREIGN KEY (school_id) REFERENCES schools_demographics(school_id)
);

-- Schools Performance Table
CREATE TABLE IF NOT EXISTS schools_performance (
    school_id VARCHAR PRIMARY KEY,
    graduation_rate DECIMAL(5,2),
    test_scores_avg DECIMAL(4,1),
    college_readiness_score DECIMAL(4,1),
    attendance_rate DECIMAL(5,2),
    teacher_student_ratio DECIMAL(5,2),
    FOREIGN KEY (school_id) REFERENCES schools_demographics(school_id)
);

-- Create indexes for common query patterns
CREATE INDEX IF NOT EXISTS idx_county ON schools_demographics(county);
CREATE INDEX IF NOT EXISTS idx_low_income ON schools_demographics(low_income_percentage);
CREATE INDEX IF NOT EXISTS idx_tech_spending ON schools_funding(per_pupil_tech_spending);
CREATE INDEX IF NOT EXISTS idx_graduation_rate ON schools_performance(graduation_rate);
CREATE INDEX IF NOT EXISTS idx_stem_program ON schools_demographics(has_stem_program);

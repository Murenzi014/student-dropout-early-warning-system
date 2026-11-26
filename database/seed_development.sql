-- Fictional development records only. Do not use in production.

INSERT INTO programmes (id, programme_code, programme_name, department, is_active)
VALUES
    ('11111111-1111-4111-8111-111111111111', 'CS', 'Computer Science', 'Computing', TRUE),
    ('22222222-2222-4222-8222-222222222222', 'BA', 'Business Administration', 'Business', TRUE),
    ('33333333-3333-4333-8333-333333333333', 'PSY', 'Psychology', 'Social Sciences', TRUE),
    ('44444444-4444-4444-8444-444444444444', 'ENG', 'Engineering', 'Engineering', TRUE)
ON CONFLICT (programme_code) DO NOTHING;

INSERT INTO academic_periods (id, academic_year, term_name, start_date, end_date)
VALUES
    ('aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa', '2025/26', 'Sem 1', '2025-09-01', '2025-12-31'),
    ('bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb', '2025/26', 'Sem 2', '2026-01-15', '2026-05-30')
ON CONFLICT (academic_year, term_name) DO NOTHING;

INSERT INTO profiles (id, full_name, role, department, is_active)
VALUES
    ('dddddddd-dddd-4ddd-8ddd-dddddddddddd', 'Amina Ndayisenga', 'Academic Advisor', 'Student Success', TRUE),
    ('eeeeeeee-eeee-4eee-8eee-eeeeeeeeeeee', 'Joel Mugenzi', 'Registrar', 'Registry', TRUE)
ON CONFLICT (id) DO NOTHING;

INSERT INTO students (id, student_number, programme_id, study_year, enrollment_date, enrollment_status)
VALUES
    ('01234567-89ab-4cde-8f01-000000000001', 'STU-20241', '11111111-1111-4111-8111-111111111111', 3, '2024-09-12', 'active'),
    ('01234567-89ab-4cde-8f01-000000000002', 'STU-20318', '22222222-2222-4222-8222-222222222222', 2, '2024-09-10', 'active'),
    ('01234567-89ab-4cde-8f01-000000000003', 'STU-20187', '33333333-3333-4333-8333-333333333333', 1, '2025-09-16', 'active')
ON CONFLICT (student_number) DO NOTHING;

INSERT INTO academic_records (id, student_id, academic_period_id, gpa, credits_attempted, credits_earned, failed_courses, attendance_rate)
VALUES
    ('abcdef01-2345-4abc-8def-000000000001', '01234567-89ab-4cde-8f01-000000000001', 'aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa', 2.61, 48, 42, 2, 72.00),
    ('abcdef01-2345-4abc-8def-000000000002', '01234567-89ab-4cde-8f01-000000000002', 'aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa', 3.01, 48, 48, 1, 81.00)
ON CONFLICT (student_id, academic_period_id) DO NOTHING;

INSERT INTO intervention_types (id, name, description, is_active)
VALUES
    ('f0f0f0f0-0000-4f00-8f00-000000000001', 'Academic advising', 'Support to improve course planning and engagement.', TRUE),
    ('f0f0f0f0-0000-4f00-8f00-000000000002', 'Tutoring referral', 'Peer or faculty tutoring support.', TRUE)
ON CONFLICT (name) DO NOTHING;

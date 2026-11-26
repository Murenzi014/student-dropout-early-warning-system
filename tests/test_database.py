from pathlib import Path


def test_schema_contains_required_tables():
    schema_path = Path(__file__).resolve().parents[1] / 'database' / 'schema.sql'
    content = schema_path.read_text(encoding='utf-8')
    for name in ['profiles', 'students', 'academic_records', 'predictions', 'alerts', 'interventions']:
        assert name in content

"""Additive schema compatibility for existing AQVERA databases.

The project creates new tables with ``Base.metadata.create_all`` but has
existing SQLite/PostgreSQL databases whose tables predate later columns. This
module adds only the missing nullable columns required by the AI workflow. It
never drops or rewrites data.
"""

from __future__ import annotations

from sqlalchemy import inspect, text

from app.db.session import engine

_ADDITIVE_COLUMNS: dict[str, dict[str, str]] = {
    "messages": {
        "sources": "JSON",
        "attachments": "JSON",
        "evidence_type": "VARCHAR(32)",
        "provider": "VARCHAR(64)",
        "model": "VARCHAR(128)",
    },
    "uploaded_materials": {
        "course_id": "INTEGER",
    },
    "material_chunks": {
        "embedding": "JSON",
        "embedding_model": "VARCHAR(64)",
    },
    "topic_mastery": {
        "mastery_state": "VARCHAR(32)",
    },
    "comprehension_questions": {
        "mastery_recorded": "BOOLEAN DEFAULT 0",
    },
    "student_profiles": {
        "education_level": "VARCHAR(32)",
        "country": "VARCHAR(64)",
        "institution_type": "VARCHAR(32)",
        "institution_name": "VARCHAR(255)",
        "faculty": "VARCHAR(255)",
        "department": "VARCHAR(255)",
        "academic_year": "VARCHAR(32)",
        "subjects": "JSON",
        "learning_goals_list": "JSON",
        "learning_difficulties": "JSON",
        "explanation_preferences": "JSON",
        "teaching_interaction_pref": "VARCHAR(32)",
        "daily_study_time": "VARCHAR(32)",
        "study_plan_preference": "VARCHAR(32)",
        "onboarding_completed": "BOOLEAN DEFAULT 0",
        "onboarding_step": "VARCHAR(32)",
        "profile_updated_at": "DATETIME",
    },
    "courses": {
        "difficulty_level": "VARCHAR(32)",
        "estimated_hours": "FLOAT",
        "prerequisites": "TEXT",
        "learning_outcomes": "TEXT",
        "teaching_format": "VARCHAR(64)",
        "resources": "TEXT",
        "is_published": "BOOLEAN DEFAULT 0",
    },
}


def ensure_schema_compat() -> list[str]:
    """Add missing nullable columns. Returns the list of applied changes."""
    inspector = inspect(engine)
    tables = set(inspector.get_table_names())
    applied: list[str] = []

    with engine.begin() as connection:
        for table_name, columns in _ADDITIVE_COLUMNS.items():
            if table_name not in tables:
                continue
            existing = {
                column["name"]
                for column in inspector.get_columns(table_name)
            }
            for column_name, column_type in columns.items():
                if column_name in existing:
                    continue
                connection.execute(
                    text(
                        f'ALTER TABLE "{table_name}" '
                        f'ADD COLUMN "{column_name}" {column_type}'
                    )
                )
                applied.append(f"{table_name}.{column_name}")

    return applied

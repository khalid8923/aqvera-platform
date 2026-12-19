"""Add universal adaptive learning schema.

Adds the domain-driven academic knowledge architecture:
academic_domains -> subjects -> concepts (with prerequisite graph), diagnostic
sessions/answers/results, learning paths/steps/revisions, and per-concept
student mastery. All tables are additive; no existing table or column is
modified. All student-scoped tables carry a user_id foreign key with cascade.

Revision ID: a1b2c3d4e5f6
Revises: b7c8d9e0f1a2
Create Date: 2026-12-12
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = 'a1b2c3d4e5f6'
down_revision: Union[str, Sequence[str], None] = 'b7c8d9e0f1a2'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        'academic_domains',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('key', sa.String(length=64), nullable=False),
        sa.Column('label', sa.String(length=255), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=False),
        sa.Column('order_index', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=False),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(op.f('ix_academic_domains_key'), 'academic_domains', ['key'], unique=True)
    op.create_index(op.f('ix_academic_domains_is_active'), 'academic_domains', ['is_active'], unique=False)

    op.create_table(
        'subjects',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('domain_id', sa.Integer(), nullable=False),
        sa.Column('key', sa.String(length=64), nullable=False),
        sa.Column('label', sa.String(length=255), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('order_index', sa.Integer(), nullable=False),
        sa.Column('is_active', sa.Boolean(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=False),
        sa.ForeignKeyConstraint(['domain_id'], ['academic_domains.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('domain_id', 'key', name='uq_subjects_domain_key'),
    )
    op.create_index(op.f('ix_subjects_domain_id'), 'subjects', ['domain_id'], unique=False)
    op.create_index(op.f('ix_subjects_is_active'), 'subjects', ['is_active'], unique=False)

    op.create_table(
        'concepts',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('subject_id', sa.Integer(), nullable=False),
        sa.Column('key', sa.String(length=64), nullable=False),
        sa.Column('label', sa.String(length=255), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('difficulty_level', sa.String(length=32), nullable=False),
        sa.Column('order_index', sa.Integer(), nullable=False),
        sa.Column('is_active', sa.Boolean(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=False),
        sa.ForeignKeyConstraint(['subject_id'], ['subjects.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('subject_id', 'key', name='uq_concepts_subject_key'),
    )
    op.create_index(op.f('ix_concepts_subject_id'), 'concepts', ['subject_id'], unique=False)
    op.create_index(op.f('ix_concepts_difficulty_level'), 'concepts', ['difficulty_level'], unique=False)
    op.create_index(op.f('ix_concepts_is_active'), 'concepts', ['is_active'], unique=False)

    op.create_table(
        'concept_prerequisites',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('concept_id', sa.Integer(), nullable=False),
        sa.Column('prerequisite_concept_id', sa.Integer(), nullable=False),
        sa.Column('requirement_type', sa.String(length=32), nullable=False),
        sa.ForeignKeyConstraint(['concept_id'], ['concepts.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['prerequisite_concept_id'], ['concepts.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('concept_id', 'prerequisite_concept_id', name='uq_concept_prerequisites_pair'),
    )
    op.create_index(op.f('ix_concept_prerequisites_concept_id'), 'concept_prerequisites', ['concept_id'], unique=False)
    op.create_index(op.f('ix_concept_prerequisites_prerequisite_concept_id'), 'concept_prerequisites', ['prerequisite_concept_id'], unique=False)

    op.create_table(
        'diagnostic_sessions',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('domain_id', sa.Integer(), nullable=False),
        sa.Column('status', sa.String(length=32), nullable=False),
        sa.Column('started_at', sa.DateTime(timezone=True), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=False),
        sa.Column('completed_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('session_data', sa.JSON(), nullable=True),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['domain_id'], ['academic_domains.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(op.f('ix_diagnostic_sessions_user_id'), 'diagnostic_sessions', ['user_id'], unique=False)
    op.create_index(op.f('ix_diagnostic_sessions_domain_id'), 'diagnostic_sessions', ['domain_id'], unique=False)
    op.create_index(op.f('ix_diagnostic_sessions_status'), 'diagnostic_sessions', ['status'], unique=False)

    op.create_table(
        'diagnostic_questions',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('session_id', sa.Integer(), nullable=False),
        sa.Column('domain_id', sa.Integer(), nullable=False),
        sa.Column('concept_id', sa.Integer(), nullable=True),
        sa.Column('question_text', sa.Text(), nullable=False),
        sa.Column('question_type', sa.String(length=32), nullable=False),
        sa.Column('options', sa.JSON(), nullable=True),
        sa.Column('correct_answer', sa.Text(), nullable=True),
        sa.Column('rubric', sa.JSON(), nullable=True),
        sa.Column('difficulty', sa.String(length=32), nullable=False),
        sa.Column('order_index', sa.Integer(), nullable=False),
        sa.Column('source_evidence_ids', sa.JSON(), nullable=True),
        sa.Column('is_ai_generated', sa.Boolean(), nullable=False),
        sa.ForeignKeyConstraint(['session_id'], ['diagnostic_sessions.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['domain_id'], ['academic_domains.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['concept_id'], ['concepts.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(op.f('ix_diagnostic_questions_session_id'), 'diagnostic_questions', ['session_id'], unique=False)
    op.create_index(op.f('ix_diagnostic_questions_concept_id'), 'diagnostic_questions', ['concept_id'], unique=False)

    op.create_table(
        'diagnostic_answers',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('session_id', sa.Integer(), nullable=False),
        sa.Column('question_id', sa.Integer(), nullable=False),
        sa.Column('answer_text', sa.Text(), nullable=True),
        sa.Column('selected_option', sa.String(length=255), nullable=True),
        sa.Column('is_correct', sa.Boolean(), nullable=True),
        sa.Column('is_partial', sa.Boolean(), nullable=False),
        sa.Column('score', sa.Float(), nullable=True),
        sa.Column('difficulty_at_time', sa.String(length=32), nullable=True),
        sa.Column('answered_at', sa.DateTime(timezone=True), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=False),
        sa.ForeignKeyConstraint(['session_id'], ['diagnostic_sessions.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['question_id'], ['diagnostic_questions.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(op.f('ix_diagnostic_answers_session_id'), 'diagnostic_answers', ['session_id'], unique=False)
    op.create_index(op.f('ix_diagnostic_answers_question_id'), 'diagnostic_answers', ['question_id'], unique=False)

    op.create_table(
        'diagnostic_results',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('session_id', sa.Integer(), nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('domain_id', sa.Integer(), nullable=False),
        sa.Column('level', sa.String(length=32), nullable=False),
        sa.Column('confidence', sa.Float(), nullable=False),
        sa.Column('strengths', sa.JSON(), nullable=True),
        sa.Column('weaknesses', sa.JSON(), nullable=True),
        sa.Column('misconceptions', sa.JSON(), nullable=True),
        sa.Column('missing_prerequisites', sa.JSON(), nullable=True),
        sa.Column('concept_levels', sa.JSON(), nullable=True),
        sa.Column('profile_snapshot', sa.JSON(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=False),
        sa.ForeignKeyConstraint(['session_id'], ['diagnostic_sessions.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['domain_id'], ['academic_domains.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('session_id', name='uq_diagnostic_results_session'),
    )
    op.create_index(op.f('ix_diagnostic_results_user_id'), 'diagnostic_results', ['user_id'], unique=False)
    op.create_index(op.f('ix_diagnostic_results_domain_id'), 'diagnostic_results', ['domain_id'], unique=False)
    op.create_index(op.f('ix_diagnostic_results_level'), 'diagnostic_results', ['level'], unique=False)

    op.create_table(
        'learning_paths',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('domain_id', sa.Integer(), nullable=False),
        sa.Column('diagnostic_result_id', sa.Integer(), nullable=True),
        sa.Column('starting_level', sa.String(length=32), nullable=False),
        sa.Column('status', sa.String(length=32), nullable=False),
        sa.Column('title', sa.String(length=255), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('path_data', sa.JSON(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=False),
        sa.Column('completed_at', sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['domain_id'], ['academic_domains.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['diagnostic_result_id'], ['diagnostic_results.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(op.f('ix_learning_paths_user_id'), 'learning_paths', ['user_id'], unique=False)
    op.create_index(op.f('ix_learning_paths_domain_id'), 'learning_paths', ['domain_id'], unique=False)
    op.create_index(op.f('ix_learning_paths_status'), 'learning_paths', ['status'], unique=False)

    op.create_table(
        'learning_path_steps',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('path_id', sa.Integer(), nullable=False),
        sa.Column('concept_id', sa.Integer(), nullable=True),
        sa.Column('subject_id', sa.Integer(), nullable=True),
        sa.Column('objective_id', sa.Integer(), nullable=True),
        sa.Column('lesson_id', sa.Integer(), nullable=True),
        sa.Column('step_type', sa.String(length=32), nullable=False),
        sa.Column('order_index', sa.Integer(), nullable=False),
        sa.Column('rationale', sa.Text(), nullable=True),
        sa.Column('mastery_required', sa.Float(), nullable=False),
        sa.Column('status', sa.String(length=32), nullable=False),
        sa.Column('mastery_threshold', sa.Float(), nullable=False),
        sa.Column('completed_at', sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(['path_id'], ['learning_paths.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['concept_id'], ['concepts.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['subject_id'], ['subjects.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['objective_id'], ['learning_objectives.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['lesson_id'], ['lessons.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(op.f('ix_learning_path_steps_path_id'), 'learning_path_steps', ['path_id'], unique=False)
    op.create_index(op.f('ix_learning_path_steps_concept_id'), 'learning_path_steps', ['concept_id'], unique=False)
    op.create_index(op.f('ix_learning_path_steps_status'), 'learning_path_steps', ['status'], unique=False)

    op.create_table(
        'path_revisions',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('path_id', sa.Integer(), nullable=False),
        sa.Column('revised_from_step_id', sa.Integer(), nullable=True),
        sa.Column('reason', sa.Text(), nullable=False),
        sa.Column('trigger', sa.String(length=32), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=False),
        sa.ForeignKeyConstraint(['path_id'], ['learning_paths.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['revised_from_step_id'], ['learning_path_steps.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(op.f('ix_path_revisions_path_id'), 'path_revisions', ['path_id'], unique=False)
    op.create_index(op.f('ix_path_revisions_trigger'), 'path_revisions', ['trigger'], unique=False)

    op.create_table(
        'student_concept_mastery',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('concept_id', sa.Integer(), nullable=False),
        sa.Column('estimated_mastery', sa.Float(), nullable=False),
        sa.Column('confidence', sa.Float(), nullable=False),
        sa.Column('evidence_count', sa.Integer(), nullable=False),
        sa.Column('mastery_state', sa.String(length=32), nullable=False),
        sa.Column('last_interaction_at', sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['concept_id'], ['concepts.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('user_id', 'concept_id', name='uq_student_concept_mastery_user_concept'),
    )
    op.create_index(op.f('ix_student_concept_mastery_user_id'), 'student_concept_mastery', ['user_id'], unique=False)
    op.create_index(op.f('ix_student_concept_mastery_concept_id'), 'student_concept_mastery', ['concept_id'], unique=False)
    op.create_index(op.f('ix_student_concept_mastery_mastery_state'), 'student_concept_mastery', ['mastery_state'], unique=False)


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index(op.f('ix_student_concept_mastery_mastery_state'), table_name='student_concept_mastery')
    op.drop_index(op.f('ix_student_concept_mastery_concept_id'), table_name='student_concept_mastery')
    op.drop_index(op.f('ix_student_concept_mastery_user_id'), table_name='student_concept_mastery')
    op.drop_table('student_concept_mastery')
    op.drop_index(op.f('ix_path_revisions_trigger'), table_name='path_revisions')
    op.drop_index(op.f('ix_path_revisions_path_id'), table_name='path_revisions')
    op.drop_table('path_revisions')
    op.drop_index(op.f('ix_learning_path_steps_status'), table_name='learning_path_steps')
    op.drop_index(op.f('ix_learning_path_steps_concept_id'), table_name='learning_path_steps')
    op.drop_index(op.f('ix_learning_path_steps_path_id'), table_name='learning_path_steps')
    op.drop_table('learning_path_steps')
    op.drop_index(op.f('ix_learning_paths_status'), table_name='learning_paths')
    op.drop_index(op.f('ix_learning_paths_domain_id'), table_name='learning_paths')
    op.drop_index(op.f('ix_learning_paths_user_id'), table_name='learning_paths')
    op.drop_table('learning_paths')
    op.drop_index(op.f('ix_diagnostic_results_level'), table_name='diagnostic_results')
    op.drop_index(op.f('ix_diagnostic_results_domain_id'), table_name='diagnostic_results')
    op.drop_index(op.f('ix_diagnostic_results_user_id'), table_name='diagnostic_results')
    op.drop_table('diagnostic_results')
    op.drop_index(op.f('ix_diagnostic_answers_question_id'), table_name='diagnostic_answers')
    op.drop_index(op.f('ix_diagnostic_answers_session_id'), table_name='diagnostic_answers')
    op.drop_table('diagnostic_answers')
    op.drop_index(op.f('ix_diagnostic_questions_concept_id'), table_name='diagnostic_questions')
    op.drop_index(op.f('ix_diagnostic_questions_session_id'), table_name='diagnostic_questions')
    op.drop_table('diagnostic_questions')
    op.drop_index(op.f('ix_diagnostic_sessions_status'), table_name='diagnostic_sessions')
    op.drop_index(op.f('ix_diagnostic_sessions_domain_id'), table_name='diagnostic_sessions')
    op.drop_index(op.f('ix_diagnostic_sessions_user_id'), table_name='diagnostic_sessions')
    op.drop_table('diagnostic_sessions')
    op.drop_index(op.f('ix_concept_prerequisites_prerequisite_concept_id'), table_name='concept_prerequisites')
    op.drop_index(op.f('ix_concept_prerequisites_concept_id'), table_name='concept_prerequisites')
    op.drop_table('concept_prerequisites')
    op.drop_index(op.f('ix_concepts_is_active'), table_name='concepts')
    op.drop_index(op.f('ix_concepts_difficulty_level'), table_name='concepts')
    op.drop_index(op.f('ix_concepts_subject_id'), table_name='concepts')
    op.drop_table('concepts')
    op.drop_index(op.f('ix_subjects_is_active'), table_name='subjects')
    op.drop_index(op.f('ix_subjects_domain_id'), table_name='subjects')
    op.drop_table('subjects')
    op.drop_index(op.f('ix_academic_domains_is_active'), table_name='academic_domains')
    op.drop_index(op.f('ix_academic_domains_key'), table_name='academic_domains')
    op.drop_table('academic_domains')

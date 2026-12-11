"""Simplified edition: remove quizzes, attempts, topics and mastery (only grounded chat and summaries remain).

Drops every table that only quizzes, quiz attempts, course topics and mastery used, and the quiz link of
``generation_jobs``. Summaries, combined summaries, conversations, documents, usage and every other table keep all their
rows. Quiz generation jobs are deleted first (nothing can run them any more).

``generation_jobs`` loses ``quiz_id``, which has a foreign key, so SQLite must rebuild that table (batch mode). That is
safe here: no table refers to ``generation_jobs``, so the rebuild's ``DROP TABLE`` cascades into nothing (unlike the
FK-parent rebuilds that 0009 / 0010 had to avoid). Its partial unique index is dropped before and recreated after, so
the rebuild never depends on reflecting a partial index.

The downgrade recreates the dropped tables, columns and indexes exactly as 0006-0011 left them, empty: removed data is
not restored.

Revision ID: 0012_remove_quiz_mastery
Revises: 0011_practice_plans
Create Date: 2026-12-11
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

from backend.app.db.base import UTCDateTime

revision: str = "0012_remove_quiz_mastery"
down_revision: str | None = "0011_practice_plans"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

ACTIVE_SUMMARY = sa.text("kind = 'summary' AND status IN ('queued', 'running')")
ACTIVE_QUIZ = sa.text("quiz_id IS NOT NULL AND status IN ('queued', 'running')")
IN_PROGRESS_ONLY = sa.text("status = 'in_progress'")
GENERATING_PLAN = sa.text("status = 'generating' AND plan_key IS NOT NULL")

#: children first, so no drop ever cascades into a table that still exists
DROPPED = ("mastery_events", "topic_aliases", "course_topics", "attempt_results", "attempt_answers", "quiz_attempts",
           "quiz_answer_keys", "quiz_questions", "quiz_sources")


def upgrade() -> None:
    op.execute(sa.text("DELETE FROM generation_jobs WHERE kind = 'quiz' OR quiz_id IS NOT NULL"))
    op.drop_index("uq_generation_jobs_active_quiz", table_name="generation_jobs")
    op.drop_index("uq_generation_jobs_active_summary", table_name="generation_jobs")
    with op.batch_alter_table("generation_jobs") as batch:
        batch.drop_constraint("fk_generation_jobs_quiz_id_quizzes", type_="foreignkey")
        batch.drop_column("quiz_id")
    op.create_index("uq_generation_jobs_active_summary", "generation_jobs", ["document_id"], unique=True,
                    sqlite_where=ACTIVE_SUMMARY, postgresql_where=ACTIVE_SUMMARY)
    for table in DROPPED:
        op.drop_table(table)
    op.drop_table("quizzes")


def downgrade() -> None:
    op.create_table(
        "quizzes",
        sa.Column("owner_id", sa.String(length=36), nullable=False),
        sa.Column("course_id", sa.String(length=36), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("status", sa.String(length=16), nullable=False),
        sa.Column("invalid_reason", sa.String(length=32), nullable=True),
        sa.Column("error_code", sa.String(length=32), nullable=True),
        sa.Column("notice", sa.Text(), nullable=True),
        sa.Column("requested_count", sa.Integer(), nullable=False),
        sa.Column("question_count", sa.Integer(), nullable=False),
        sa.Column("question_types", sa.JSON(), nullable=False),
        sa.Column("model", sa.String(length=100), nullable=True),
        sa.Column("generated_at", UTCDateTime(), nullable=True),
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("created_at", UTCDateTime(), nullable=False),
        sa.Column("updated_at", UTCDateTime(), nullable=False),
        sa.Column("generation", sa.Integer(), server_default="0", nullable=False),
        sa.Column("generation_mode", sa.String(length=16), nullable=False, server_default="standard"),
        sa.Column("practice_plan", sa.JSON(), nullable=True),
        sa.Column("plan_key", sa.String(length=64), nullable=True),
        sa.ForeignKeyConstraint(["course_id"], ["courses.id"], name="fk_quizzes_course_id_courses", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["owner_id"], ["users.id"], name="fk_quizzes_owner_id_users", ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name="pk_quizzes"),
    )
    op.create_index("ix_quizzes_course_id", "quizzes", ["course_id"])
    op.create_index("ix_quizzes_owner_id", "quizzes", ["owner_id"])
    op.create_index("uq_quizzes_generating_plan", "quizzes", ["owner_id", "course_id", "plan_key"], unique=True,
                    sqlite_where=GENERATING_PLAN, postgresql_where=GENERATING_PLAN)

    op.drop_index("uq_generation_jobs_active_summary", table_name="generation_jobs")
    with op.batch_alter_table("generation_jobs") as batch:
        batch.add_column(sa.Column("quiz_id", sa.String(length=36), nullable=True))
        batch.create_foreign_key("fk_generation_jobs_quiz_id_quizzes", "quizzes", ["quiz_id"], ["id"],
                                 ondelete="CASCADE")
    op.create_index("uq_generation_jobs_active_summary", "generation_jobs", ["document_id"], unique=True,
                    sqlite_where=ACTIVE_SUMMARY, postgresql_where=ACTIVE_SUMMARY)
    op.create_index("uq_generation_jobs_active_quiz", "generation_jobs", ["quiz_id"], unique=True,
                    sqlite_where=ACTIVE_QUIZ, postgresql_where=ACTIVE_QUIZ)

    op.create_table(
        "quiz_questions",
        sa.Column("quiz_id", sa.String(length=36), nullable=False),
        sa.Column("owner_id", sa.String(length=36), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("type", sa.String(length=16), nullable=False),
        sa.Column("stem", sa.Text(), nullable=False),
        sa.Column("options", sa.JSON(), nullable=True),
        sa.Column("topic", sa.String(length=80), nullable=False),
        sa.Column("difficulty", sa.String(length=8), nullable=False),
        sa.Column("cognitive_level", sa.String(length=16), nullable=False),
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("topic_id", sa.String(length=36), nullable=True),
        sa.ForeignKeyConstraint(["owner_id"], ["users.id"], name="fk_quiz_questions_owner_id_users",
                                ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["quiz_id"], ["quizzes.id"], name="fk_quiz_questions_quiz_id_quizzes",
                                ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name="pk_quiz_questions"),
    )
    op.create_index("ix_quiz_questions_quiz_id", "quiz_questions", ["quiz_id"])
    op.create_index("ix_quiz_questions_topic_id", "quiz_questions", ["topic_id"])
    op.create_table(
        "quiz_sources",
        sa.Column("quiz_id", sa.String(length=36), nullable=False),
        sa.Column("owner_id", sa.String(length=36), nullable=False),
        sa.Column("document_id", sa.String(length=36), nullable=False),
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.ForeignKeyConstraint(["owner_id"], ["users.id"], name="fk_quiz_sources_owner_id_users", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["quiz_id"], ["quizzes.id"], name="fk_quiz_sources_quiz_id_quizzes",
                                ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name="pk_quiz_sources"),
    )
    op.create_index("ix_quiz_sources_document_id", "quiz_sources", ["document_id"])
    op.create_index("ix_quiz_sources_quiz_id", "quiz_sources", ["quiz_id"])
    op.create_table(
        "quiz_answer_keys",
        sa.Column("question_id", sa.String(length=36), nullable=False),
        sa.Column("quiz_id", sa.String(length=36), nullable=False),
        sa.Column("owner_id", sa.String(length=36), nullable=False),
        sa.Column("correct_index", sa.Integer(), nullable=True),
        sa.Column("correct_bool", sa.Boolean(), nullable=True),
        sa.Column("rationales", sa.JSON(), nullable=False),
        sa.Column("evidence", sa.Text(), nullable=False),
        sa.Column("source_chunk_ids", sa.JSON(), nullable=False),
        sa.Column("source_document_ids", sa.JSON(), nullable=False),
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.ForeignKeyConstraint(["owner_id"], ["users.id"], name="fk_quiz_answer_keys_owner_id_users",
                                ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["question_id"], ["quiz_questions.id"],
                                name="fk_quiz_answer_keys_question_id_quiz_questions", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["quiz_id"], ["quizzes.id"], name="fk_quiz_answer_keys_quiz_id_quizzes",
                                ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name="pk_quiz_answer_keys"),
        sa.UniqueConstraint("question_id", name="uq_quiz_answer_keys_question_id"),
    )
    op.create_index("ix_quiz_answer_keys_quiz_id", "quiz_answer_keys", ["quiz_id"])

    op.create_table(
        "quiz_attempts",
        sa.Column("owner_id", sa.String(length=36), nullable=False),
        sa.Column("course_id", sa.String(length=36), nullable=False),
        sa.Column("quiz_id", sa.String(length=36), nullable=False),
        sa.Column("quiz_generation", sa.Integer(), nullable=False),
        sa.Column("parent_attempt_id", sa.String(length=36), nullable=True),
        sa.Column("status", sa.String(length=16), nullable=False),
        sa.Column("expired_reason", sa.String(length=32), nullable=True),
        sa.Column("question_ids", sa.JSON(), nullable=False),
        sa.Column("started_at", UTCDateTime(), nullable=False),
        sa.Column("submitted_at", UTCDateTime(), nullable=True),
        sa.Column("score", sa.Integer(), nullable=True),
        sa.Column("max_score", sa.Integer(), nullable=False),
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("created_at", UTCDateTime(), nullable=False),
        sa.Column("updated_at", UTCDateTime(), nullable=False),
        sa.ForeignKeyConstraint(["course_id"], ["courses.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["owner_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["quiz_id"], ["quizzes.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_quiz_attempts_owner_id_quiz_id", "quiz_attempts", ["owner_id", "quiz_id"])
    op.create_index("uq_quiz_attempts_in_progress", "quiz_attempts", ["owner_id", "quiz_id"], unique=True,
                    sqlite_where=IN_PROGRESS_ONLY, postgresql_where=IN_PROGRESS_ONLY)
    op.create_table(
        "attempt_answers",
        sa.Column("attempt_id", sa.String(length=36), nullable=False),
        sa.Column("owner_id", sa.String(length=36), nullable=False),
        sa.Column("question_id", sa.String(length=36), nullable=False),
        sa.Column("choice", sa.Integer(), nullable=True),
        sa.Column("value", sa.Boolean(), nullable=True),
        sa.Column("saved_at", UTCDateTime(), nullable=False),
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.ForeignKeyConstraint(["attempt_id"], ["quiz_attempts.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["owner_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("attempt_id", "question_id", name="uq_attempt_answers_attempt_question"),
    )
    op.create_table(
        "attempt_results",
        sa.Column("attempt_id", sa.String(length=36), nullable=False),
        sa.Column("owner_id", sa.String(length=36), nullable=False),
        sa.Column("question_id", sa.String(length=36), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("type", sa.String(length=16), nullable=False),
        sa.Column("stem", sa.Text(), nullable=False),
        sa.Column("options", sa.JSON(), nullable=True),
        sa.Column("topic", sa.String(length=80), nullable=False),
        sa.Column("difficulty", sa.String(length=8), nullable=False),
        sa.Column("cognitive_level", sa.String(length=16), nullable=False),
        sa.Column("answer_choice", sa.Integer(), nullable=True),
        sa.Column("answer_value", sa.Boolean(), nullable=True),
        sa.Column("answered", sa.Boolean(), nullable=False),
        sa.Column("correct_choice", sa.Integer(), nullable=True),
        sa.Column("correct_value", sa.Boolean(), nullable=True),
        sa.Column("correct", sa.Boolean(), nullable=False),
        sa.Column("evidence", sa.Text(), nullable=False),
        sa.Column("rationale", sa.Text(), nullable=True),
        sa.Column("rationale_chosen", sa.Text(), nullable=True),
        sa.Column("citation", sa.JSON(), nullable=True),
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.ForeignKeyConstraint(["attempt_id"], ["quiz_attempts.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["owner_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("attempt_id", "question_id", name="uq_attempt_results_attempt_question"),
    )

    op.create_table(
        "course_topics",
        sa.Column("owner_id", sa.String(length=36), nullable=False),
        sa.Column("course_id", sa.String(length=36), nullable=False),
        sa.Column("canonical_name", sa.String(length=80), nullable=False),
        sa.Column("normalized_key", sa.String(length=80), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("status", sa.String(length=16), nullable=False, server_default="active"),
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("created_at", UTCDateTime(), nullable=False),
        sa.Column("updated_at", UTCDateTime(), nullable=False),
        sa.ForeignKeyConstraint(["owner_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["course_id"], ["courses.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("course_id", "normalized_key", name="uq_course_topics_course_key"),
    )
    op.create_index("ix_course_topics_owner_course", "course_topics", ["owner_id", "course_id"])
    op.create_table(
        "topic_aliases",
        sa.Column("topic_id", sa.String(length=36), nullable=False),
        sa.Column("course_id", sa.String(length=36), nullable=False),
        sa.Column("owner_id", sa.String(length=36), nullable=False),
        sa.Column("raw_label", sa.String(length=80), nullable=False),
        sa.Column("normalized_key", sa.String(length=80), nullable=False),
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("created_at", UTCDateTime(), nullable=False),
        sa.ForeignKeyConstraint(["topic_id"], ["course_topics.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["course_id"], ["courses.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["owner_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("course_id", "raw_label", name="uq_topic_aliases_course_label"),
    )
    op.create_index("ix_topic_aliases_topic_id", "topic_aliases", ["topic_id"])
    op.create_table(
        "mastery_events",
        sa.Column("owner_id", sa.String(length=36), nullable=False),
        sa.Column("course_id", sa.String(length=36), nullable=False),
        sa.Column("topic_id", sa.String(length=36), nullable=False),
        sa.Column("quiz_id", sa.String(length=36), nullable=False),
        sa.Column("attempt_id", sa.String(length=36), nullable=False),
        sa.Column("attempt_result_id", sa.String(length=36), nullable=False),
        sa.Column("question_id", sa.String(length=36), nullable=False),
        sa.Column("observed_at", UTCDateTime(), nullable=False),
        sa.Column("correct", sa.Boolean(), nullable=False),
        sa.Column("answered", sa.Boolean(), nullable=False),
        sa.Column("earned_points", sa.Float(), nullable=False),
        sa.Column("possible_points", sa.Float(), nullable=False),
        sa.Column("question_type", sa.String(length=16), nullable=False),
        sa.Column("difficulty", sa.String(length=8), nullable=False),
        sa.Column("cognitive_level", sa.String(length=16), nullable=False),
        sa.Column("event_type", sa.String(length=24), nullable=False),
        sa.Column("evidence_version", sa.String(length=24), nullable=False),
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("created_at", UTCDateTime(), nullable=False),
        sa.ForeignKeyConstraint(["owner_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["course_id"], ["courses.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["topic_id"], ["course_topics.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["quiz_id"], ["quizzes.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["attempt_id"], ["quiz_attempts.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["attempt_result_id"], ["attempt_results.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("attempt_result_id", name="uq_mastery_events_attempt_result"),
    )
    op.create_index("ix_mastery_events_owner_course_topic", "mastery_events",
                    ["owner_id", "course_id", "topic_id", "observed_at"])
    op.create_index("ix_mastery_events_attempt_id", "mastery_events", ["attempt_id"])

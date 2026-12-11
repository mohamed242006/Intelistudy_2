"""Migration safety: 0009's downgrade keeps every row (fix after Sprint 2; docs/SPRINT1_SECURITY_REPORT.md, S1-05),
and 0012 (simplified edition) removes the quiz and mastery data without touching summaries.

The first version of 0009 dropped ``course_summaries.dedupe_key`` inside ``batch_alter_table``, which makes SQLite
rebuild the table (copy, ``DROP TABLE course_summaries``, rename). With foreign keys on, that drop cascaded into
``course_summary_sources`` and ``generation_jobs`` (both ``ON DELETE CASCADE`` to the summary) and deleted them. The
fix drops the column natively (``ALTER TABLE ... DROP COLUMN``, SQLite 3.35+), which rebuilds nothing.

These tests build realistic data (a course, two source documents, a single-document summary, a combined summary with
two source rows and its generation job, and a queued combined summary) and count every table at risk through
head -> 0009 -> 0008 -> 0009 -> head (which crosses 0012's downgrade and upgrade too), with
``PRAGMA foreign_key_check`` after each step.
"""

from __future__ import annotations

import uuid

from sqlalchemy import func, inspect, select, text

from backend.app.db.models import Course, CourseSummary, CourseSummarySource, Document, GenerationJob, Summary
from backend.app.db.session import create_db_engine
from backend.tests.m4_base import FACTS, M4Case, summary_reply
from backend.tests.test_g6_course_summaries import _migrate_to, _revision

AT_RISK = (Course, Document, CourseSummary, CourseSummarySource, GenerationJob, Summary)
REMOVED_TABLES = {"quizzes", "quiz_sources", "quiz_questions", "quiz_answer_keys", "quiz_attempts", "attempt_answers",
                  "attempt_results", "course_topics", "topic_aliases", "mastery_events"}


class MigrationCase(M4Case):
    def setUp(self) -> None:
        super().setUp()
        self.doc_cells = self.deck(self.a, self.a_token, self.a_course, "cells.pptx", [FACTS[0], FACTS[1]])
        self.doc_nerves = self.deck(self.a, self.a_token, self.a_course, "nerves.pptx", [FACTS[2], FACTS[3]])
        self.use(summary_reply)

    def snapshot(self) -> dict[str, int]:
        with self.db() as session:
            return {m.__tablename__: int(session.scalar(select(func.count()).select_from(m)) or 0) for m in AT_RISK}

    def engine_run(self, fn: object) -> object:
        engine = create_db_engine(self.settings.database_url)
        try:
            with engine.connect() as connection:
                return fn(connection)  # type: ignore[operator]
        finally:
            engine.dispose()

    def foreign_key_violations(self) -> list[tuple[object, ...]]:
        return self.engine_run(  # type: ignore[return-value]
            lambda c: [tuple(row) for row in c.execute(text("PRAGMA foreign_key_check"))])

    def tables(self) -> set[str]:
        return set(self.engine_run(lambda c: inspect(c).get_table_names()))  # type: ignore[call-overload]

    def realistic_data(self) -> None:
        self.summary_ok(self.a, self.a_token, self.doc_cells)
        combined = self.a.post(f"/api/v1/courses/{self.a_course}/summaries", headers=self.bearer(self.a_token),
                               json={"document_ids": [self.doc_cells, self.doc_nerves]})
        self.assertEqual(combined.status_code, 202, combined.text)
        self.generate()
        queued = self.a.post(f"/api/v1/courses/{self.a_course}/summaries", headers=self.bearer(self.a_token),
                             json={"document_ids": [self.doc_nerves, self.doc_cells]})  # left queued on purpose
        self.assertEqual(queued.status_code, 202, queued.text)


class Migration0009DowngradeTests(MigrationCase):
    def test_s1_mig_01_downgrade_to_0008_and_back_keeps_every_row(self) -> None:
        url = self.settings.database_url
        self.realistic_data()
        before = self.snapshot()
        self.assertGreaterEqual(before["course_summary_sources"], 4)  # two combined summaries, two sources each
        self.assertGreaterEqual(before["generation_jobs"], 2)
        self.assertEqual(self.foreign_key_violations(), [])
        for revision, down in (("0009_atomic_generation_dedup", True), ("0008_course_summaries", True),
                               ("0009_atomic_generation_dedup", False), ("head", False)):
            with self.subTest(step=revision, down=down):
                _migrate_to(url, revision, down=down)
                from backend.app.db.migrate import head_revision

                self.assertEqual(_revision(url), head_revision() if revision == "head" else revision)
                self.assertEqual(self.snapshot(), before)  # nothing deleted on the way down or back up
                self.assertEqual(self.foreign_key_violations(), [])  # no orphan rows
        # the upgraded database still works: the summary reads, its generation is still deduplicated
        listed = self.a.get(f"/api/v1/courses/{self.a_course}/summaries", headers=self.bearer(self.a_token))
        self.assertEqual(listed.status_code, 200)
        self.assertEqual(len(listed.json()["items"]), 2)
        again = self.a.post(f"/api/v1/courses/{self.a_course}/summaries", headers=self.bearer(self.a_token),
                            json={"document_ids": [self.doc_nerves, self.doc_cells]})
        self.assertEqual(again.status_code, 200)  # the queued one is found again via its re-derived dedupe key


class Migration0012SimplificationTests(MigrationCase):
    def test_simplify_mig_01_upgrading_an_0011_database_drops_quiz_data_and_keeps_summaries(self) -> None:
        url = self.settings.database_url
        self.realistic_data()
        before = self.snapshot()
        _migrate_to(url, "0011_practice_plans", down=True)  # the full-featured schema
        self.assertEqual(_revision(url), "0011_practice_plans")
        self.assertLessEqual(REMOVED_TABLES, self.tables())
        now = "2026-12-01 10:00:00.000000"
        quiz_id = str(uuid.uuid4())
        with self.db() as session:  # what an existing full-featured database holds: a quiz, its source and a job
            session.execute(text(
                "INSERT INTO quizzes (id, owner_id, course_id, title, status, requested_count, question_count, "
                "question_types, generation, generation_mode, created_at, updated_at) "
                "VALUES (:id, :o, :c, 'Quiz', 'generating', 5, 0, '[\"mcq\"]', 0, 'standard', :t, :t)"),
                {"id": quiz_id, "o": self.a_id, "c": self.a_course, "t": now})
            session.execute(text(
                "INSERT INTO quiz_sources (id, quiz_id, owner_id, document_id) VALUES (:id, :q, :o, :d)"),
                {"id": str(uuid.uuid4()), "q": quiz_id, "o": self.a_id, "d": self.doc_cells})
            session.execute(text(
                "INSERT INTO generation_jobs (id, owner_id, course_id, kind, quiz_id, status, attempts, created_at, "
                "updated_at) VALUES (:id, :o, :c, 'quiz', :q, 'queued', 0, :t, :t)"),
                {"id": str(uuid.uuid4()), "o": self.a_id, "c": self.a_course, "q": quiz_id, "t": now})
            session.commit()
        self.assertEqual(self.foreign_key_violations(), [])
        _migrate_to(url, "head")
        from backend.app.db.migrate import head_revision

        self.assertEqual(_revision(url), head_revision())
        self.assertEqual(self.tables() & REMOVED_TABLES, set())  # every quiz, attempt and mastery table is gone
        self.assertEqual(self.snapshot(), before)  # the quiz job was deleted, every summary row and job kept
        self.assertEqual(self.foreign_key_violations(), [])
        with self.db() as session:
            kinds = set(session.scalars(select(GenerationJob.kind)))
        self.assertNotIn("quiz", kinds)
        # summaries still work after the upgrade
        self.assertEqual(self.get_summary(self.a, self.a_token, self.doc_cells).json()["status"], "ready")
        self.assertEqual(self.generate(), 1)  # the queued combined summary runs
        listed = self.a.get(f"/api/v1/courses/{self.a_course}/summaries", headers=self.bearer(self.a_token)).json()
        self.assertEqual({item["status"] for item in listed["items"]}, {"ready"})

    def test_simplify_mig_02_downgrading_0012_restores_the_empty_quiz_schema(self) -> None:
        url = self.settings.database_url
        self.realistic_data()
        before = self.snapshot()
        _migrate_to(url, "0011_practice_plans", down=True)
        self.assertLessEqual(REMOVED_TABLES, self.tables())
        with self.db() as session:
            self.assertEqual(session.scalar(text("SELECT count(*) FROM quizzes")), 0)  # removed data is not restored
        self.assertEqual(self.snapshot(), before)
        self.assertEqual(self.foreign_key_violations(), [])
        _migrate_to(url, "head")
        self.assertEqual(self.snapshot(), before)

"""Deletion rules for generated content (M4 gate T-1, contract ISO-03). Imports models only, so the document deletion
path can call it without pulling in the generation stack."""

from __future__ import annotations

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from backend.app.db.models import CourseSummary, CourseSummarySource, Document, GenerationJob, Summary


def on_document_purged(session: Session, document: Document) -> None:
    """Team decision T-1, applied before the document row is deleted (same transaction as the caller's)."""
    session.execute(delete(Summary).where(Summary.document_id == document.id))  # T-1
    session.execute(delete(GenerationJob).where(GenerationJob.document_id == document.id))
    # T-1 for combined summaries: they contain this document's text, so they are deleted with it (jobs, sources first,
    # explicitly, whatever the database's cascade does).
    combined = select(CourseSummarySource.summary_id).where(CourseSummarySource.document_id == document.id,
                                                             CourseSummarySource.owner_id == document.owner_id)
    summary_ids = set(session.scalars(combined))
    if summary_ids:
        session.execute(delete(GenerationJob).where(GenerationJob.course_summary_id.in_(summary_ids)))
        session.execute(delete(CourseSummarySource).where(CourseSummarySource.summary_id.in_(summary_ids)))
        session.execute(delete(CourseSummary).where(CourseSummary.id.in_(summary_ids)))
    session.flush()

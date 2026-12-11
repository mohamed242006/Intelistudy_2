"""M4 test helpers: multi-page documents, the generation runner, and deterministic scripted models that build valid
summaries from the sources in their prompt (so tests can then break one property at a time)."""

from __future__ import annotations

import io
import re
from collections.abc import Sequence
from typing import Any

import fitz
from pptx import Presentation
from sqlalchemy import func, select

from ai.answering.llm import ScriptedLLM
from ai.answering.models import Message
from backend.app.db.models import GenerationJob, LlmUsage
from backend.tests.m3_base import ChatCase

SOURCE = re.compile(r'<source id="(S\d+)"[^>]*>\n(.*?)\n</source>', re.DOTALL)
SENTENCE = re.compile(r"(?<=[.!?])\s+")

#: distinct facts per page (each sentence is a possible question)
FACTS = [
    "Mitochondria produce cellular energy through oxidative phosphorylation. Ribosomes assemble proteins from "
    "messenger templates. Lysosomes digest worn organelles with acidic enzymes.",
    "Photosynthesis converts sunlight into chemical energy inside chloroplasts. Stomata regulate gas exchange on leaf "
    "surfaces. Xylem vessels transport water upward from roots.",
    "Neurons transmit electrical impulses along myelinated axons. Synapses release neurotransmitters into narrow "
    "clefts. Dendrites receive incoming signals from neighbouring cells.",
    "Enzymes lower activation energy for biochemical reactions. Substrates bind enzymes at specific active sites. "
    "Temperature changes alter enzyme folding and activity.",
]


def pdf_pages(texts: Sequence[str]) -> bytes:
    document = fitz.open()
    for number, text in enumerate(texts, start=1):
        page = document.new_page()
        page.insert_text((50, 60), f"Chapter {number}", fontsize=22, fontname="hebo")  # a real heading per page
        page.insert_textbox(fitz.Rect(50, 90, 550, 800), text, fontsize=11)
    data = document.tobytes()
    document.close()
    return bytes(data)


def pptx_slides(texts: Sequence[str]) -> bytes:
    """One slide per text, each its own section (parent) with the title as heading."""
    deck = Presentation()
    for number, text in enumerate(texts, start=1):
        slide = deck.slides.add_slide(deck.slide_layouts[1])
        slide.shapes.title.text = f"Topic {number}"
        slide.placeholders[1].text = text
    buffer = io.BytesIO()
    deck.save(buffer)
    return buffer.getvalue()


def sources_of(messages: Sequence[Message]) -> list[tuple[str, str]]:
    return SOURCE.findall(messages[-1].content)


def sentences(text: str) -> list[str]:
    return [s.strip() for s in SENTENCE.split(text) if len(re.findall(r"[A-Za-z]{3,}", s)) >= 4]


def summary_reply(messages: Sequence[Message]) -> str:
    """One block per source: its first sentence, cited."""
    blocks = []
    for tag, text in sources_of(messages):
        first = next(iter(sentences(text)), "")
        if first:
            blocks.append(f"### [{tag}]\n{first.rstrip('.')} [{tag}].")
    return "\n\n".join(blocks)


class M4Case(ChatCase):
    def pdf(self, client: Any, token: str, course_id: str, name: str, pages: Sequence[str] = tuple(FACTS)) -> str:
        document_id = str(self.upload_ok(client, token, course_id, (name, pdf_pages(pages)))[0]["id"])
        self.process()
        return document_id

    def deck(self, client: Any, token: str, course_id: str, name: str, texts: Sequence[str] = tuple(FACTS)) -> str:
        document_id = str(self.upload_ok(client, token, course_id, (name, pptx_slides(texts)))[0]["id"])
        self.process()
        return document_id

    def generate(self) -> int:
        return int(self.app.state.generation_runner.run_pending())

    def use(self, replies: Any) -> ScriptedLLM:
        llm: ScriptedLLM = self.set_model(replies)
        return llm

    # ------------------------------------------------------------------------------------------ summaries
    def post_summary(self, client: Any, token: str, document_id: str, **body: Any) -> Any:
        return client.post(f"/api/v1/documents/{document_id}/summary", json=body, headers=self.bearer(token))

    def get_summary(self, client: Any, token: str, document_id: str) -> Any:
        return client.get(f"/api/v1/documents/{document_id}/summary", headers=self.bearer(token))

    def summary_ok(self, client: Any, token: str, document_id: str, **body: Any) -> dict[str, Any]:
        response = self.post_summary(client, token, document_id, **body)
        self.assertIn(response.status_code, (200, 202), response.text)
        self.generate()
        view = self.get_summary(client, token, document_id)
        self.assertEqual(view.status_code, 200, view.text)
        return dict(view.json())

    # ---------------------------------------------------------------------------------------- inspection
    def count(self, model: Any, *where: Any) -> int:
        with self.db() as session:
            return int(session.scalar(select(func.count()).select_from(model).where(*where)) or 0)

    def jobs(self) -> int:
        return self.count(GenerationJob)

    def usage(self, user_id: str) -> int:
        with self.db() as session:
            return int(session.scalar(select(func.coalesce(func.sum(
                LlmUsage.prompt_tokens + LlmUsage.completion_tokens), 0)).where(LlmUsage.owner_id == user_id)) or 0)

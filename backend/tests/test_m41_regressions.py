"""M4.1 regressions from the manual DeepSeek run on a real journal PDF (docs/project_context.md, M4.1).

F-M4-05: the sentence splitter broke "the U.S. (26.8%)" and "Syst Rev. 2021;10(1):89" in two; grounding removed the
first half and kept an orphaned fragment that was shown to the student. The SOURCE string below is a verbatim
extraction from that PDF (an open-access article).

(The F-M4-06 quiz-evidence regressions were removed with quiz generation in the simplified edition.)
"""

from __future__ import annotations

import unittest

from ai.answering import citations
from ai.answering.llm import ScriptedLLM
from ai.answering.models import ContextBundle
from backend.app.services import summaries
from backend.app.services.sources import Section

SHY = "­"

# Verbatim extracted text (page 5 of the run's PDF), including its soft-hyphen and bare line breaks.
SOURCE_MODELS = (
    f"Most models (71.8%) were based on sin{SHY}\ngle-country data, with China (50.7%) and the U.S. (26.8%)\n"
    f"being the most common sources The models predomi{SHY}\nnantly focused on hospitalized patients (87.3%) with con{SHY}\n"
    "firmed COVID-19 (94.4%)."
)


def section(text: str, key: str = "d1:p7", page: int = 7, heading: str = "Results") -> Section:
    return Section(key=key, document_id="d1", file_name="paper.pdf", citation_label=f"p. {page}", page=page, slide=None,
                   heading=heading, text=text, tokens=len(text) // 4)


class AbbreviationSplittingTest(unittest.TestCase):
    """F-M4-05: common abbreviations do not end a sentence."""

    def parse(self, text: str) -> list[str]:
        bundle = ContextBundle(question="q", sources=(section(SOURCE_MODELS).source("S1"),), tokens=10)
        return [s.text for s in citations.parse(text, bundle).sentences]

    def test_abbreviations_keep_the_sentence_whole(self) -> None:
        for text in ["China (50.7%) and the U.S. (26.8%) were the most common sources [S1].",
                     "Patients in the U.K. (8.5%) were fewer [S1].",
                     "The PRISMA statement appeared in Syst Rev. 2021;10(1):89 [S1].",
                     "Dr. Partheniadis extracted the data [S1].",
                     "Prof. Haidich supervised the work [S1].",
                     "Predictors included age, sex, etc. (see Table 2) [S1].",
                     "Results appear in Vol. 13 of the journal [S1].",
                     "The search covered MEDLINE, e.g. (via Ovid), and Scopus [S1]."]:
            with self.subTest(text=text):
                self.assertEqual(len(self.parse(text)), 1, self.parse(text))

    def test_real_sentence_ends_still_split(self) -> None:
        self.assertEqual(len(self.parse("Dr. Smith wrote it [S1]. The end came later [S1].")), 2)
        self.assertEqual(len(self.parse("Most were retrospective [S1]. 53 studies met the criteria [S1].")), 2)


class SummaryFragmentsTest(unittest.TestCase):
    """F-M4-05 end to end: the reply shapes from the run no longer leave orphaned fragments in a summary."""

    def summarize(self, reply: str) -> list[str]:
        sections = [section(SOURCE_MODELS, key="d1:p5", page=5),
                    section("14. Page MJ, McKenzie JE, Bossuyt PM, et al. The PRISMA 2020 statement: an updated "
                            "guideline for reporting systematic reviews. Syst Rev. 2021;10(1):89.", key="d1:p11",
                            page=11, heading="References")]
        result = summaries.summarize(sections, ScriptedLLM([reply]), batch_tokens=10_000, max_tokens=500)
        return [s["text"] for s in result.sections]

    def test_no_orphaned_fragment_survives(self) -> None:
        texts = " ".join(self.summarize(
            "### [S1]\nThe models predominantly focused on hospitalized patients (87.3%) with confirmed COVID-19 "
            "(94.4%) [S1]. Most models were based on single-country data, with China (50.7%) and the U.S. (26.8%) "
            "the most common sources [S1].\n\n### [S2]\nThe PRISMA 2020 statement is an updated guideline for "
            "reporting systematic reviews [S2]. It appeared in Syst Rev. 2021;10(1):89 [S2]."))
        self.assertIn("hospitalized patients (87.3%)", texts)
        self.assertIn("PRISMA 2020 statement", texts)
        self.assertNotRegex(texts, r"(?:^|\]\.?\s)\(26\.8%\)")
        self.assertNotRegex(texts, r"(?:^|\]\.?\s)2021;10\(1\):89")

    def test_a_citation_number_fragment_is_not_a_sentence(self) -> None:
        texts = " ".join(self.summarize(
            "### [S2]\nThe PRISMA 2020 statement is an updated guideline for reporting systematic reviews [S2]. "
            "It is listed as Res Synth Methods. 2021;10(1):89 [S2]."))
        self.assertIn("PRISMA 2020 statement", texts)
        self.assertNotIn("2021;10(1):89", texts)


if __name__ == "__main__":
    unittest.main()

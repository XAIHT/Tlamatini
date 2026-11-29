# Created by Angela López Mendoza · @angelahack1
# Tlamatini Author Banner — do not remove
"""A silent TOC/auxiliary change still requires another real compiler pass.

These tests simulate only the external engine; the agent's convergence loop,
on-disk reference snapshots and delivery verdict run unchanged. The visible
PDF matrix separately checks actual MiKTeX output and table-of-contents pages.
"""
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

try:
    from .test_latexer_agent import _m
except ImportError:
    from test_latexer_agent import _m


class ConvergenceTests(unittest.TestCase):
    def setUp(self):
        self.agent = _m()
        scratch_root = Path(os.environ.get("TLAMATINI_TEMP") or Path(__file__).resolve().parents[2] / "Temp")
        scratch_root.mkdir(parents=True, exist_ok=True)
        temporary = tempfile.TemporaryDirectory(prefix="latexer-convergence-", dir=scratch_root)
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.source = self.root / "doc.tex"
        self.source.write_text(r"\documentclass{article}\begin{document}Body.\end{document}", encoding="utf-8")
        self.tools = dict(engine="pdflatex", latex="test-engine", distribution="test",
                          latexmk_usable=False, latexmk="", biber="", bibtex="",
                          makeindex="", makeglossaries="")

    def write_state(self, state):
        for name, text in state.items():
            target = self.root / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(text, encoding="utf-8")
            # Metadata deliberately remains identical: content is the evidence.
            os.utime(target, (1_700_000_000, 1_700_000_000))

    def compile_sequence(self, states, *, max_passes=5, initial=None, warning="", latexmk=False, rc=0):
        self.write_state(initial or {})
        calls = []

        def engine(_argv, **_kwargs):
            index = len(calls)
            calls.append(index)
            self.write_state(states[min(index, len(states) - 1)])
            (self.root / "unrelated.aux").write_text(str(index), encoding="utf-8")
            (self.root / "doc.pdf").write_bytes(b"%PDF-1.4 test delivery fixture")
            (self.root / "doc.log").write_text(
                warning + "\nOutput written on doc.pdf (1 page, 31 bytes).", encoding="utf-8")
            return rc, "", ""

        tools = dict(self.tools, latexmk_usable=latexmk, latexmk="test-latexmk" if latexmk else "")
        with patch.object(self.agent, "_run_cmd", side_effect=engine):
            result = self.agent._compile(str(self.source), dict(
                use_latexmk=latexmk, max_passes=max_passes), tools, {})
        self.assertEqual(result["passes"], len(calls))
        return result

    def test_silent_toc_changes_require_a_pass_that_reads_the_final_contents(self):
        first = {"doc.aux": "labels1", "doc.toc": "page1"}
        final = {"doc.aux": "labels2", "doc.toc": "page2"}
        result = self.compile_sequence([first, final, final])
        self.assertEqual(result["passes"], 3)
        self.assertTrue(result["converged"])
        self.assertTrue(result["ok"])
        self.assertFalse(result["diag"]["needs_rerun"])

    def test_preexisting_stable_references_finish_in_one_pass(self):
        stable = {"doc.aux": "labels", "doc.toc": "contents"}
        result = self.compile_sequence([stable], initial=stable)
        self.assertEqual(result["passes"], 1)
        self.assertTrue(result["converged"])

    def test_included_child_aux_and_custom_list_contents_are_measured(self):
        master = r"\@input{chapters/one.aux}\@writefile{loe}{entry}"
        first = {"doc.aux": master, "chapters/one.aux": "page1", "doc.loe": "list1"}
        final = {"doc.aux": master, "chapters/one.aux": "page2", "doc.loe": "list2"}
        result = self.compile_sequence([first, final, final])
        self.assertEqual(result["passes"], 3)
        self.assertTrue(result["converged"])

    def test_unrelated_aux_files_do_not_force_extra_passes(self):
        result = self.compile_sequence([{"doc.aux": "stable"}])
        self.assertEqual(result["passes"], 2)
        self.assertTrue(result["converged"])

    def test_pass_budget_exhaustion_preserves_pdf_and_aux_without_clean_verdict(self):
        result = self.compile_sequence([{"doc.toc": "page1"}, {"doc.toc": "page2"}], max_passes=2)
        self.assertTrue(result["ok"])  # compilation succeeded; source repair must not run
        self.assertFalse(result["converged"])
        self.assertIn("max_passes=2", result["convergence_reason"])
        outcome, notes = {}, []
        success = self.agent._finish_compile(result,
            dict(output_dir=str(self.root / "delivered"), filename="report.pdf", keep_aux=False),
            self.tools, outcome, notes)
        self.assertFalse(success)
        self.assertEqual(outcome["status"], "created_with_findings")
        self.assertTrue(Path(outcome["output_path"]).is_file())
        self.assertTrue((self.root / "doc.toc").is_file())
        self.assertIn("REFERENCE VERIFICATION REQUIRED", notes[0])
        with patch.object(self.agent, "_compile", return_value=result), \
                patch.object(self.agent, "_ollama_repair") as model_repair, \
                patch.object(self.agent, "_bisect_failing_blocks") as bisect:
            self.agent._compile_with_ladder(str(self.source), {}, self.tools, {})
        model_repair.assert_not_called()
        bisect.assert_not_called()

    def test_rerun_warning_also_prevents_false_convergence_at_the_limit(self):
        result = self.compile_sequence([{}], max_passes=2,
            warning="LaTeX Warning: Label(s) may have changed. Rerun to get cross-references right.")
        self.assertEqual(result["passes"], 2)
        self.assertFalse(result["converged"])

    def test_incomplete_or_external_reference_graph_is_never_certified(self):
        with patch.object(self.agent, "_REFERENCE_FILE_LIMIT", 1):
            result = self.compile_sequence([{}])
        self.assertFalse(result["converged"])
        self.assertIn("bounded convergence scan", result["convergence_reason"])
        (self.root / "doc.aux").write_text(r"\@input{../outside.aux}", encoding="utf-8")
        _state, error = self.agent._reference_state(str(self.root), "doc")
        self.assertIn("outside the project", error)

    def test_failed_latexmk_with_pdf_does_not_claim_reference_convergence(self):
        result = self.compile_sequence([{}], latexmk=True, rc=12)
        self.assertTrue(result["produced"])
        self.assertFalse(result["converged"])
        self.assertIn("latexmk", result["convergence_reason"])


if __name__ == "__main__":
    unittest.main()

# Tlamatini Author Banner — Created by Angela López Mendoza · @angelahack1
"""Preserve source line endings when Windows writes LaTeX or repair copies.

The parser already preserves literal LaTeX. Its next disk write must not turn
CRLF into CRCRLF, which a later universal-newline read sees as a blank line.
These tests exercise real files with Windows translation simulated on any OS.
Run from a verified visible console, with application-owned scratch storage.
"""
import base64
import builtins
from contextlib import ExitStack
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from agent.test_latexer_suite import _load_latexer_module


BODY = (
    r"\section{Kept content}" + "\n"
    "First paragraph.\n\nSecond paragraph.\n"
    r"\begin{tabular}{ll}" + "\n"
    r"A & B \\" + "\n"
    r"C & D \\" + "\n"
    r"\end{tabular}" + "\n"
    r"\begin{verbatim}" + "\n"
    r"literal \n and \t" + "\n\n    indented code\n"
    r"\end{verbatim}" + "\n"
)
DOCUMENT = r"\documentclass{article}" + "\n" + r"\begin{document}" + "\n" + BODY + r"\end{document}" + "\n"


def _windows_text_open(file, mode="r", *args, **kwargs):
    if "w" in mode and "b" not in mode and "newline" not in kwargs:
        kwargs["newline"] = "\r\n"
    return builtins.open(file, mode, *args, **kwargs)


class LatexerNewlineTests(unittest.TestCase):
    def setUp(self):
        self.lx = _load_latexer_module()
        # Never fall back to the OS/user-profile temp directory.
        root = Path(os.environ.get("TLAMATINI_TEMP") or Path(__file__).resolve().parents[2] / "Temp")
        root.mkdir(parents=True, exist_ok=True)
        scratch = tempfile.TemporaryDirectory(prefix="latexer-newlines-", dir=root)
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name)
        windows_open = patch.object(self.lx, "open", _windows_text_open, create=True)
        windows_open.start()
        self.addCleanup(windows_open.stop)

    def assert_source(self, path, expected):
        actual = Path(path).read_bytes()
        self.assertEqual(actual, expected.encode("utf-8"))
        self.assertNotIn(b"\r\r\n", actual)
        canonical = expected.replace("\r\n", "\n").replace("\r", "\n")
        self.assertEqual(self.lx._read_text(str(path)), canonical)

    def run_action(self, config):
        receipt = {}
        tools = dict(engine="pdflatex", latex="not-invoked", distribution="test", version_line="")
        with ExitStack() as stack:
            for name, value in (("load_config", config), ("get_agent_env", {}),
                                ("_resolve_toolchain", tools),
                                ("_preflight", {"ok": True, "fatals": [], "warnings": []}),
                                ("write_pid_file", None), ("remove_pid_file", None),
                                ("_build", {}), ("_finish_compile", True)):
                stack.enter_context(patch.object(self.lx, name, return_value=value))
            stack.enter_context(patch.object(self.lx.time, "sleep"))
            stack.enter_context(patch.object(self.lx, "_emit_section", side_effect=lambda fields, body: receipt.update(fields)))
            with self.assertRaises(SystemExit) as exited:
                self.lx.main()
            self.assertEqual(exited.exception.code, 0)
        return receipt

    def test_compile_source_preserves_lf_crlf_and_bare_cr(self):
        for number, ending in enumerate(("\n", "\r\n", "\r")):
            with self.subTest(ending=repr(ending)):
                source = DOCUMENT.replace("\n", ending)
                path, _note, error = self.lx._resolve_compile_source(
                    dict(input_text=source, projects_dir=str(self.root), filename=f"source-{number}.pdf"), {})
                self.assertEqual(error, "")
                self.assert_source(path, source)

    def test_base64_source_preserves_crlf_on_disk(self):
        source = DOCUMENT.replace("\n", "\r\n")
        config = dict(input_text="wrong", input_text_b64=base64.b64encode(source.encode()).decode(),
                      projects_dir=str(self.root), filename="base64.pdf")
        self.lx._decode_b64_fields(config)
        path, _note, error = self.lx._resolve_compile_source(config, {})
        self.assertEqual(error, "")
        self.assert_source(path, source)

    def test_fragment_wrapper_preserves_body_line_endings(self):
        body = BODY.replace("\n", "\r\n")
        config = dict(input_text=body, projects_dir=str(self.root), filename="fragment.pdf")
        expected = self.lx._wrap_fragment(body, config)
        path, _note, error = self.lx._resolve_compile_source(config, {})
        self.assertEqual(error, "")
        self.assert_source(path, expected)

    def test_authoring_and_scaffold_actions_preserve_body_line_endings(self):
        for action in ("create_file", "create_from_template", "scaffold_compile"):
            with self.subTest(action=action):
                target = self.root / f"{action}.tex"
                config = dict(action=action, tex_path=str(target), template="article", content=BODY.replace("\n", "\r\n"))
                expected = (self.lx._build_document(config) if action == "create_file"
                            else self.lx._render_template("article", config))
                self.run_action(config)
                self.assert_source(target, expected)

    def test_edit_actions_do_not_expand_replacement_line_endings(self):
        original = "Before\nANCHOR\nAfter\n"
        payload = BODY.replace("\n", "\r\n")
        for mode in ("replace", "insert_before", "insert_after", "append", "prepend"):
            with self.subTest(mode=mode):
                target = self.root / f"{mode}.tex"
                target.write_bytes(original.encode())
                expected = {"replace": original.replace("ANCHOR", payload),
                            "insert_before": original.replace("ANCHOR", payload + "ANCHOR"),
                            "insert_after": original.replace("ANCHOR", "ANCHOR" + payload),
                            "append": original + payload, "prepend": payload + original}[mode]
                self.run_action(dict(action="edit_file", tex_path=str(target), edit_mode=mode,
                                     find_text="ANCHOR", replace_text=payload))
                self.assert_source(target, expected)

    def test_repair_copies_preserve_crlf_and_original(self):
        source = DOCUMENT.replace("\n", "\r\n")
        original = self.root / "original.tex"
        original.write_bytes(source.encode())
        target = self.lx._write_working_copy(str(original), source, {})
        self.assert_source(target, source)
        side = self.lx._write_side_copy(str(original), source, "newline-check")
        self.assert_source(side, source)
        self.assert_source(original, source)

    def test_repeated_repair_roundtrips_do_not_add_blank_lines(self):
        source = DOCUMENT.replace("\n", "\r\n")
        original = self.root / "roundtrip.tex"
        for _iteration in range(5):
            target = self.lx._write_working_copy(str(original), source, {})
            source = self.lx._read_text(target)
            self.assertEqual(source, DOCUMENT)

    def test_bisect_probe_does_not_expand_assembled_line_endings(self):
        source = DOCUMENT.replace("\n", "\r\n")
        seen = []

        def compile_probe(path, *_args):
            self.assert_source(path, source)
            seen.append(path)
            return {"produced": False, "diag": {"errors": ["expected test failure"]}}

        with patch.object(self.lx, "_split_body_blocks", return_value=("head", ["one", "two"], "tail")), \
                patch.object(self.lx, "_assemble", return_value=source), \
                patch.object(self.lx, "_compile", side_effect=compile_probe):
            result = self.lx._bisect_failing_blocks(source, str(self.root / "probe.tex"), {}, {}, {}, [])
        self.assertFalse(result["ok"])
        self.assertEqual(len(seen), 1)


if __name__ == "__main__":
    unittest.main()

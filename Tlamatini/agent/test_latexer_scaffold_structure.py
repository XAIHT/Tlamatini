# Created by Angela López Mendoza · @angelahack1
# Tlamatini Author Banner — do not remove
"""Regressions for duplicated front matter and nearly empty chapter pages.

The November 28 report supplied its own abstract, TOC and chapters. The scaffold
prepended another TOC and an empty Introduction, while report.cls placed the
abstract in a separate vertically centred title page. Paragraph-spacing edits
cannot repair those structural page breaks.
"""
import unittest

try:
    from .test_latexer_agent import _m
except ImportError:
    from test_latexer_agent import _m


class ScaffoldStructureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.agent = _m()
        cls.design, _ = cls.agent._style_modules()

    def render(self, template, body, style):
        return self.agent._render_template(template, dict(
            title="Execution report", content=body, style=style,
            style_decoration="none", style_cover=False))

    def test_report_body_owns_front_matter_and_first_chapter(self):
        body = ("\n\\begin{abstract}\nObservable execution pipeline.\n\\end{abstract}\n"
                "\\tableofcontents\n\\chapter{Execution}\n"
                "First paragraph.\n\nSecond paragraph with $x_{i}^{2}$.\n")
        for style in ("", "tlamatini_celestial"):
            with self.subTest(style=style):
                source = self.render("report", body, style)
                self.assertIn(body, source)  # paragraphs, math and whitespace survive
                self.assertEqual(source.count(r"\tableofcontents"), 1)
                self.assertEqual(source.count(r"\chapter{"), 1)
                self.assertNotIn(r"\chapter{Introduction}", source)
                self.assertNotIn(r"\chapter{Introducción}", source)

    def test_authored_article_and_book_headings_are_not_prefixed_by_samples(self):
        for template, heading in (("article", "section"), ("spanish-article", "section"),
                                  ("book", "chapter")):
            body = "\\%s{Actual first heading}\nAuthored text.\n" % heading
            for style in ("", "scholarly"):
                with self.subTest(template=template, style=style):
                    source = self.render(template, body, style)
                    self.assertIn(body, source)
                    self.assertNotIn("{Introduction}", source)
                    self.assertNotIn("{Introducción}", source)

    def test_book_keeps_one_body_toc(self):
        body = "\\tableofcontents\n\\chapter{First}\nBody."
        for style in ("", "scholarly"):
            source = self.render("book", body, style)
            self.assertEqual(source.count(r"\tableofcontents"), 1)
            self.assertIn(body, source)

    def test_authored_introduction_and_literal_blank_lines_survive(self):
        body = ("\\chapter{Introduction}\nA real introduction.\n\n"
                "\\begin{lstlisting}\nfirst line\n\nthird line\n\\end{lstlisting}\n")
        for style in ("", "blueprint"):
            source = self.render("report", body, style)
            self.assertIn(body, source)
            self.assertEqual(source.count(r"\chapter{Introduction}"), 1)

    def test_literal_toc_examples_do_not_disable_the_generated_contents(self):
        examples = (
            "% \\tableofcontents is documented here\n",
            r"\verb|\tableofcontents|" + "\n",
            r"\lstinline[language=TeX]!\tableofcontents!" + "\n",
            "\\begin{lstlisting}\n\\tableofcontents\n\\end{lstlisting}\n",
            "\\begin{verbatim}\n\\tableofcontents\n\\end{verbatim}\n",
            "\\begin{minted}{latex}\n\\tableofcontents\n\\end{minted}\n",
        )
        for example in examples:
            body = "\\chapter{Examples}\n" + example
            for style in ("", "blueprint"):
                with self.subTest(example=example, style=style):
                    source = self.render("report", body, style)
                    prefix, suffix = source.split(body, 1)
                    self.assertEqual(prefix.count(r"\tableofcontents"), 1)
                    self.assertNotIn(r"\tableofcontents", suffix)

    def test_escaped_percent_does_not_hide_a_real_toc(self):
        body = r"\% This is literal text. \tableofcontents" + "\n\\chapter{Actual}Text."
        self.assertTrue(self.design.body_has_command(body, "tableofcontents"))
        for style in ("", "blueprint"):
            self.assertEqual(self.render("report", body, style).count(r"\tableofcontents"), 1)

    def test_braced_inline_listing_is_literal_without_hiding_later_commands(self):
        for example in (r"\lstinline{\tableofcontents}",
                        r"\lstinline[language=TeX]{\texttt{nested} \tableofcontents}",
                        r"\lstinline{\verb|\tableofcontents}"):
            self.assertFalse(self.design.body_has_command(example, "tableofcontents"))
            self.assertTrue(self.design.body_has_command(example + r" \tableofcontents", "tableofcontents"))
            self.assertTrue(self.design.body_has_command(example + r" \tableofcontents |", "tableofcontents"))
            for style in ("", "blueprint"):
                body = "\\chapter{Examples}\n" + example
                source = self.render("report", body, style)
                self.assertIn(body, source)
                self.assertEqual(source.split(body, 1)[0].count(r"\tableofcontents"), 1)

    def test_new_report_abstract_flows_normally_and_uses_localized_name(self):
        body = r"\begin{abstract}Short summary.\end{abstract}"
        for style in ("", "scholarly"):
            source = self.render("report", body, style)
            self.assertIn(self.design.INLINE_REPORT_ABSTRACT, source)
            self.assertLess(source.index(self.design.INLINE_REPORT_ABSTRACT),
                            source.index(r"\begin{document}"))
            self.assertIn(r"\section*{\abstractname}", source)
            self.assertNotIn(r"\begin{titlepage}", self.design.INLINE_REPORT_ABSTRACT)
            self.assertIn(body, source)

    def test_string_and_detokenize_examples_do_not_own_the_contents(self):
        for example in (r"\string\tableofcontents",
                        "\\string % ignored comment\n\\tableofcontents",
                        r"\detokenize{\tableofcontents}",
                        "\\detokenize{\\texttt{nested}\n\\tableofcontents}",
                        "\\detokenize{literal % ignored }\n\\tableofcontents}"):
            with self.subTest(example=example):
                self.assertFalse(self.design.body_has_command(example, "tableofcontents"))
                self.assertTrue(self.design.body_has_command(example + "\n\\tableofcontents", "tableofcontents"))
                for style in ("", "blueprint"):
                    body = "\\chapter{Examples}\n" + example
                    source = self.render("report", body, style)
                    self.assertIn(body, source)
                    self.assertEqual(source.split(body, 1)[0].count(r"\tableofcontents"), 1)

    def test_other_classes_keep_their_abstract_behavior(self):
        for template in ("article", "book", "beamer", "letter"):
            for style in ("", "scholarly"):
                source = self.render(template, "Authored text.", style)
                self.assertNotIn(self.design.INLINE_REPORT_ABSTRACT, source)

    def test_discrete_report_and_wrapped_fragment_share_inline_abstract(self):
        body = r"\begin{abstract}Author summary.\end{abstract}"
        for style in ("", "scholarly"):
            cfg = dict(documentclass="report", content=body, style=style)
            for source in (self.agent._build_document(cfg), self.agent._wrap_fragment(body, cfg)):
                self.assertIn(self.design.INLINE_REPORT_ABSTRACT, source)
                self.assertIn(body, source)

    def test_supplied_cv_and_homework_body_has_no_sample_filler(self):
        for template in ("cv", "homework"):
            body = ("\\section{Authored section}\nReal qualifications or problem statements.\n\n"
                    "\\begin{enumerate}\n\\item An authored item.\n\\end{enumerate}\n")
            for style in ("", "scholarly"):
                with self.subTest(template=template, style=style):
                    source = self.render(template, body, style)
                    prefix, suffix = source.split(body, 1)
                    scaffold = prefix + suffix
                    for sample in (r"\section{Experience}", r"\section{Education}",
                                   r"\section{Skills}", "Degree --- Institution --- Year",
                                   "Skill one", "Write the solution here", r"\int_{0}^{\infty}"):
                        self.assertNotIn(sample, scaffold)
                    self.assertEqual(source.count(r"\begin{enumerate}"), 1)
                    self.assertTrue(self.agent._is_full_document(source))
                    self.assertTrue(self.agent._validate_source(source)["ok"])

    def test_authored_cv_and_homework_sample_words_are_not_rewritten(self):
        body = ("\\section{Experience}\nDegree --- Institution --- Year\n\n"
                "\\section{Skills}\nSkill one\n"
                "\\textit{Solution.} Write the solution here, e.g.\n")
        for template in ("cv", "homework"):
            for style in ("", "scholarly"):
                source = self.render(template, body, style)
                self.assertIn(body, source)
                self.assertEqual(source.count("Degree --- Institution --- Year"), 1)
                self.assertEqual(source.count("Write the solution here"), 1)

    def test_empty_plain_cv_and_homework_keep_editable_examples(self):
        cv = self.render("cv", "", "")
        self.assertIn(r"\section{Experience}", cv)
        self.assertIn("Degree --- Institution --- Year", cv)
        self.assertIn("Skill one", cv)
        homework = self.render("homework", "", "")
        self.assertIn(r"\begin{enumerate}", homework)
        self.assertIn("Write the solution here", homework)
        self.assertIn(r"\int_{0}^{\infty}", homework)

    def test_empty_scaffolds_still_offer_a_sample_heading(self):
        for template, heading in (("article", "section"), ("report", "chapter"), ("book", "chapter")):
            for style in ("", "scholarly"):
                source = self.render(template, "", style)
                self.assertIn("\\%s{Introduction}" % heading, source)
                self.assertIn("Replace this paragraph", source)


if __name__ == "__main__":
    unittest.main()

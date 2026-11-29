# Created by Angela López Mendoza · @angelahack1
# Tlamatini Author Banner — do not remove
"""Spacing is an explicit scaffold choice, never an edit to authored source."""
import unittest

try:
    from .test_latexer_agent import _m
except ImportError:
    from test_latexer_agent import _m


class SpacingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.agent = _m()
        cls.design, cls.styles = cls.agent._style_modules()

    def test_compact_all_styles_preserve_body_and_class_structure(self):
        body = ("\\chapter{Authored chapter}\nParagraph one.\n\nParagraph two.\n"
                "\\begin{lstlisting}\nfirst\n\nthird\n\\end{lstlisting}\n"
                "\\newpage\nA deliberate page.\n")
        for style in self.styles.STYLES:
            with self.subTest(style=style):
                source = self.agent._render_template('report', dict(
                    style=style, style_spacing='compact', content=body))
                self.assertIn(body, source)
                self.assertNotIn(r'\chapter{Introduction}', source)
                self.assertNotIn(r'\titleclass{\chapter}', source)
                self.assertIn(r'\raggedbottom', source)
                self.assertIn(r'\linespread{1}', source)

    def test_compact_does_not_change_palette_or_font_sizes(self):
        import re
        config = dict(style='tlamatini_celestial', content='A paragraph.')
        normal = self.design.render_document(config, 'article')
        compact = self.design.render_document(dict(config, style_spacing='compact'), 'article')
        for pattern in (r'\\definecolor[^\n]+', r'\\documentclass[^\n]+',
                        r'\\fontsize[^\n]+', r'basicstyle=[^\n]+'):
            self.assertEqual(re.findall(pattern, normal), re.findall(pattern, compact))
        self.assertIn(r'\setlength{\parskip}{3pt', compact)
        self.assertIn(r'\renewcommand{\arraystretch}{1.05}', compact)
        self.assertIn('parsep=0pt', compact)

    def test_invalid_density_is_refused_before_authoring(self):
        self.assertTrue(self.agent._style_preflight('create_file', dict(
            style='tlamatini', style_spacing='tiny')))

    def test_density_cannot_be_silently_ignored_without_a_style(self):
        for action in ('create_file', 'scaffold_compile', 'compile', 'compile_project'):
            self.assertTrue(self.agent._style_preflight(action, dict(style_spacing='compact')))

    def test_compact_beamer_is_explicitly_refused(self):
        with self.assertRaisesRegex(ValueError, 'Beamer'):
            self.design.render_document(dict(style='tlamatini', style_spacing='compact'), 'beamer')
        normal = self.design.render_document(dict(style='tlamatini'), 'beamer')
        self.assertNotIn(r'\raggedbottom', normal)
        self.assertNotIn(r'\usepackage{enumitem}', normal)

    def test_compact_letter_avoids_document_heading_packages(self):
        source = self.design.render_document(dict(style='tlamatini', style_spacing='compact'), 'letter')
        self.assertNotIn(r'\setlist', source)
        self.assertNotIn(r'\titlespacing', source)
        self.assertIn(r'\linespread{1}', source)

    def test_complete_source_remains_author_owned(self):
        source = r'\documentclass{report}\begin{document}A\newpage B\end{document}'
        cfg = dict(style='tlamatini', style_spacing='compact', input_text=source)
        self.assertTrue(self.agent._style_preflight('compile', cfg))


if __name__ == '__main__':
    unittest.main()

# Created by Angela López Mendoza · @angelahack1
# Tlamatini Author Banner — do not remove
"""Real MiKTeX spacing checks. Run from a verified visible foreground console.

Writes PDFs, page PNGs and measurements only beneath --output. Optional
--incident-source reads a saved blueprint without modifying the original.
No model calls, repair ladder, source deletion, builds or database access.
"""
import argparse
import hashlib
import importlib.util
import json
import logging
import os
from pathlib import Path
import re
import sys

BODY = r"""\section{Spacing sentinel}
First paragraph: text stays readable without enlarged vertical gaps. The same
font size and content are used in both spacing modes.

Second paragraph: compact layout changes spacing, never the words in the report.
\subsection{Lists, equations and tables}
\begin{itemize}
\item First list item with a second sentence.
\item Second list item with a second sentence.
\item Third list item with a second sentence.
\end{itemize}
\begin{equation} E=mc^2 \end{equation}
\noindent\begin{tabularx}{\linewidth}{@{}lX@{}}
\toprule Element & Purpose \\
\midrule Alpha & A sentence that wraps naturally within its own column. \\
Beta & Another sentence that wraps naturally within its own column. \\
\bottomrule
\end{tabularx}
\begin{TLcallout}{Callout sentinel}
First callout paragraph.

Second callout paragraph stays inside the same breakable component.
\end{TLcallout}
\begin{lstlisting}
first_code_line

third_code_line
\end{lstlisting}
\subsection{Diagram and final paragraph}
\begin{center}
\begin{tikzpicture}
\node[draw,text width=3cm] (a) {A bounded diagram};
\node[draw,text width=3cm] (b) at (5,0) {Complete content};
\draw[->] (a) -- (b);
\end{tikzpicture}
\end{center}
FINAL SPACING SENTINEL. All requested elements remain in the saved PDF.
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--incident-source', type=Path)
    args = parser.parse_args()
    dest = args.output.resolve()
    dest.mkdir(parents=True, exist_ok=True)
    scratch = dest / 'scratch'
    scratch.mkdir(exist_ok=True)
    for name in ('TEMP', 'TMP', 'TLAMATINI_TEMP'):
        os.environ[name] = str(scratch)
    root = Path(__file__).resolve().parents[1]
    folder = root / 'Tlamatini' / 'agent' / 'agents' / 'latexer'
    sys.path.insert(0, str(folder))
    import fitz
    import latexer_design as design
    cwd, handlers = os.getcwd(), list(logging.getLogger().handlers)
    try:
        spec = importlib.util.spec_from_file_location('spacing_agent', folder / 'latexer.py')
        agent = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(agent)
    finally:
        os.chdir(cwd)
        logging.getLogger().handlers[:] = handlers
    checks = []

    def compile_one(name, cfg, template=None, incident=False):
        work = dest / name
        work.mkdir(exist_ok=True)
        config = dict(engine='pdflatex', use_latexmk=False, repair=False,
                      shell_escape=False, auto_install_packages=False,
                      command_timeout=120, max_passes=5, bibliography='none', **cfg)
        source = (agent._render_template(template, config) if template else
                  agent._build_document(config))
        tex = work / 'sample.tex'
        tex.write_text(source, encoding='utf-8', newline='')
        chain = agent._resolve_toolchain(config, dict(os.environ))
        if not chain['latex']:
            raise RuntimeError('Requested real engine unavailable: ' + config['engine'])
        result = agent._compile(str(tex), config, chain, dict(os.environ))
        row = dict(name=name, compiled=result['ok'], converged=result.get('converged', False),
                   errors=result['diag']['errors'],
                   source_sha256=hashlib.sha256(source.encode()).hexdigest(), passes=result['passes'])
        pdf_path = work / 'sample.pdf'
        if not result['ok'] or not row['converged'] or not pdf_path.is_file():
            row['diagnostics'] = result['diag']
            checks.append(row)
            (dest / 'report.json').write_text(json.dumps(checks, indent=2), encoding='utf-8')
            raise RuntimeError(json.dumps(row, indent=2))
        pdf = fitz.open(pdf_path)
        text = '\n'.join(page.get_text() for page in pdf)
        findings, bounds = [], []
        if not incident:
            for phrase in ('Spacing sentinel', 'First paragraph', 'Second paragraph',
                           'First list item', 'Second list item', 'Third list item',
                           'Alpha', 'Beta', 'First callout paragraph', 'Second callout paragraph',
                           'first_code_line', 'third_code_line', 'FINAL SPACING SENTINEL'):
                if phrase not in text:
                    findings.append('Missing: ' + phrase)
        for number, page in enumerate(pdf, 1):
            page.get_pixmap(matrix=fitz.Matrix(1.2, 1.2), alpha=False).save(work / f'page-{number:02}.png')
            for block in page.get_text('dict')['blocks']:
                for line in block.get('lines', []):
                    for span in line['spans']:
                        if span['text'].strip():
                            x0,y0,x1,y1 = span['bbox']
                            if x0 < 8 or y0 < 8 or x1 > page.rect.width-8 or y1 > page.rect.height-8:
                                findings.append(f'Page {number}: text outside page bounds: {span["text"]}')
                            if 'FINAL SPACING SENTINEL' in span['text']:
                                bounds.append(dict(page=number, y=y1))
        log = (work / 'sample.log').read_text(encoding='utf-8', errors='replace')
        overflow = re.findall(r'Overfull \\[hv]box[^\n]*', log)
        findings.extend(overflow)
        if re.search(r'headheight is too small|destination with the same identifier', log):
            findings.append('Generated header or page-anchor warning')
        row.update(pages=len(pdf), bytes=pdf_path.stat().st_size, findings=findings,
                   final_position=bounds, clean=not findings)
        if incident:
            row.update(chapters=source.count(r'\chapter{'),
                       contents=source.count(r'\tableofcontents'),
                       synthetic_intro=r'\chapter{Introduction}' in source)
            if row['contents'] != 1 or row['synthetic_intro']:
                raise AssertionError('Incident structural regression')
            # A compiler exit cannot prove that a printed TOC uses current folios.
            # Compare its printed chapter entries to real chapter headings/pages.
            chapter_titles = re.findall(r'\\chapter\{([^}]+)\}', cfg['content'])
            positions = {}
            contents_text = ''
            for page in pdf:
                value = page.get_text()
                folio_match = re.search(r'(\d+)\s*$', value)
                folio = int(folio_match[1]) if folio_match else None
                for index, title in enumerate(chapter_titles, 1):
                    if f'Chapter {index}\n' in value:
                        positions[index] = folio
                # Contents precedes the first actual chapter in this fixture.
                if not positions:
                    contents_text += value + '\n'
                elif 'Chapter 1\n' in value:
                    contents_text += value.split('Chapter 1\n', 1)[0]
            normalized_toc = re.sub(r'(?<=\w)-\s*\n\s*(?=\w)', '', contents_text)
            normalized_toc = re.sub(r'\s+', ' ', normalized_toc).replace('-', '')
            for index, title in enumerate(chapter_titles, 1):
                match = re.search(r'\b' + str(index) + r'\s+' + re.escape(title.replace('-', '')) + r'\s+(\d+)\b', normalized_toc)
                if not match or int(match[1]) != positions.get(index):
                    findings.append(f'Stale/missing TOC entry for chapter {index}: actual folio {positions.get(index)}')
            row['toc_matches_chapter_pages'] = not any('TOC entry' in x for x in findings)
            row['clean'] = not findings
        checks.append(row)
        (dest / 'report.json').write_text(json.dumps(checks, indent=2), encoding='utf-8')
        print(f'{name}: {"PASS" if row["clean"] else "FAIL"}; {len(pdf)} pages; {len(findings)} findings', flush=True)
        if findings:
            raise RuntimeError(json.dumps(row, indent=2))
        return row

    for cls in ('article', 'report', 'book'):
        positions = {}
        for density in ('normal', 'compact'):
            row = compile_one(f'{cls}-{density}', dict(
                documentclass=cls, style='tlamatini_celestial', style_spacing=density,
                content=BODY, style_cover=False))
            positions[density] = row['final_position'][-1]
        a,b = positions['normal'],positions['compact']
        if (b['page'],b['y']) >= (a['page'],a['y']-20):
            raise AssertionError(f'Compact spacing did not reduce body height: {positions}')
    for style in ('atelier', 'baby_sky', 'cyberpunk', 'cosmic_nebula', 'circuit_board'):
        compile_one(style+'-compact', dict(style=style, style_spacing='compact',
                    content=BODY, style_cover=False))
    if args.incident_source:
        original = args.incident_source.read_text(encoding='utf-8')
        body = original[original.index(r'\begin{abstract}'):original.rindex(r'\end{document}')]
        cfg = dict(style='tlamatini_celestial', style_spacing='compact',
                   style_mode='screen', style_decoration='rich', predominant_color='#22D3EE',
                   title='LaTeXer: Execution, Style, and PDF Generation',
                   subtitle='A visual engineering report on the Tlamatini typesetting pipeline',
                   author='Tlamatini', date='November 28, 2026', content=body)
        compile_one('incident-compact', cfg, template='report', incident=True)
        # This optional reproduction responds to the requested continuous layout;
        # the product default deliberately preserves authored chapter page breaks.
        cfg['content'] = '\\titleclass{\\chapter}{straight}\n' + body
        compile_one('incident-flowing', cfg, template='report', incident=True)
    print(f'ALL {len(checks)} REAL BUILDS PASSED', flush=True)


if __name__ == '__main__':
    main()

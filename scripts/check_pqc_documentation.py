# Tlamatini Author Banner — Angela López Mendoza · @angelahack1
"""Audit both tracked and new first-party documentation in this checkout.

Run from a visible Windows console. --inventory records pre-refresh findings.
The default also enforces coverage in current guides and generated documents.
Only record paths, page numbers and identifiers, never the contents of private files.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import subprocess
import xml.etree.ElementTree as ET
import zipfile

import fitz

from check_python_quality import ROOT, require_visible_console

AGENTS = ('KyberKeyGen', 'KyberEncryptor', 'KyberDecryptor', 'KyberSigner',
          'KyberVerifSign', 'KyberCertIssuer')
REQUIRED = {
    'README.md', 'BookOfTlamatini.md', 'agents_descriptions.md', 'KIMI.md',
    'CLAUDE.md', 'AGENTS.md', 'GEMINI.md', 'TLAMATINI_MCP.md',
    'Tlamatini/agent/Tlamatini.md', 'docs/post-quantum-agents.md',
    'docs/claude/agents.md', 'Tlamatini/agent/agents/flowcreator/agentic_skill.md',
    'Tlamatini-Architecture.pdf', 'tlamatini_app_summary.pdf',
    'Tlamatini_eXtended_Artificial_Intelligence_Humanly_Tempered.pptx',
}
FORMATS = {'.md', '.pdf', '.pptx'}
STALE = re.compile(
    r'\b(?:85|86|87)\s+(?:workflow agents|drag-and-drop agent types|agentes de flujo|agent types)'
    r'|\b(?:66|67|68)\s+(?:wrapped chat|chat agents|agentes de chat)'
    r'|\b(?:104|103)\s+(?:stdio|root MCP)|\b(?:110|111)\s+built-in tools', re.I)


def units(path):
    if path.suffix.lower() == '.md':
        yield path.read_text(encoding='utf-8-sig')
    elif path.suffix.lower() == '.pdf':
        with fitz.open(path) as doc:
            for page in doc:
                yield page.get_text()
    else:
        with zipfile.ZipFile(path) as archive:
            slides = [entry for entry in archive.namelist() if re.fullmatch(r'ppt/slides/slide\d+\.xml', entry)]
            for entry in sorted(slides, key=lambda name: int(re.search(r'\d+', name)[0])):
                tree = ET.fromstring(archive.read(entry))
                yield '\n'.join(''.join(t.text or '' for t in p.iterfind('.//{*}t'))
                                for p in tree.iterfind('.//{*}p'))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--inventory', action='store_true')
    args = parser.parse_args()
    require_visible_console()
    names = subprocess.check_output(
        ['git', 'ls-files', '--cached', '--others', '--exclude-standard', '-z'], cwd=ROOT,
    ).decode('utf-8').split('\0')
    paths = sorted({name for name in names if Path(name).suffix.lower() in FORMATS})
    records = {}
    errors = []
    for name in paths:
        path = ROOT / name
        if not path.is_file():
            errors.append(f'Missing document: {name}')
            continue
        pages = list(units(path))
        content = '\n'.join(pages)
        hits = {agent: [n for n, page in enumerate(pages, 1) if agent in page] for agent in AGENTS}
        found = [agent for agent, found_on in hits.items() if found_on]
        entry = {'units': len(pages), 'agents': found}
        if path.suffix.lower() == '.md':
            entry['review_lines'] = [n for n, line in enumerate(content.splitlines(), 1) if STALE.search(line)]
            entry['mentions_kyber'] = 'kyber' in content.lower()
        else:
            entry['pages_or_slides'] = hits
            print(name, len(pages), 'pages/slides,', len(found), 'agents', flush=True)
        records[name] = entry
        if name in REQUIRED:
            missing = [agent for agent in AGENTS if not hits[agent]]
            if missing:
                errors.append(f'{name}: missing {", ".join(missing)}')
        if name in REQUIRED and 'LegacyBufferKeys' not in content:
            errors.append(f'{name}: missing the separate LegacyBufferKeys identity')
        if name == 'tlamatini_app_summary.pdf' or (name.endswith('.pptx') and name in REQUIRED):
            # A file-tree occurrence cannot stand in for the actual usage guide.
            if not any('ML-KEM-1024' in p and 'ML-DSA-87' in p and 'KyberSigner' in p for p in pages):
                errors.append(f'{name}: no combined KEM and signature explanation')
    errors.extend(f'Missing from inventory: {name}' for name in sorted(REQUIRED - records.keys()))
    counts = {suffix: sum(Path(p).suffix.lower() == suffix for p in records) for suffix in sorted(FORMATS)}
    output = ROOT / 'Temp' / 'pqc-documentation'
    output.mkdir(parents=True, exist_ok=True)
    report = output / ('inventory.json' if args.inventory else 'audit.json')
    report.write_text(json.dumps({'counts': counts, 'findings': errors, 'files': records},
                                 indent=2, ensure_ascii=False), encoding='utf-8')
    print('Inspected', counts, 'in', ROOT.name)
    for error in errors:
        print('FINDING', error)
    print('Report:', report)
    return int(bool(errors) and not args.inventory)


if __name__ == '__main__':
    raise SystemExit(main())

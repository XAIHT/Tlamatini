# Tlamatini — Created by Angela López Mendoza · @angelahack1
"""Render real RC templates for a visible browser review without starting Django.

Run from a verified visible development console, then open the generated files
in a headed browser. No application models, credentials, database or services
are loaded. This is source-template evidence, not Google or device acceptance.
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
from pathlib import Path
import shutil
from types import SimpleNamespace
from unittest.mock import patch

from django.conf import settings
from django.template import Context, Engine
import django


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    output = args.output.resolve()
    if any(part.casefold() in {"users", "documents and settings"} for part in output.parts):
        parser.error("Preview evidence must stay in application-owned storage outside user profiles.")
    if output.exists():
        parser.error("Use a fresh evidence directory to preserve earlier results.")
    agent = root / "Tlamatini/agent"
    source = agent / "remote_controller_views.py"
    tree = ast.parse(source.read_text(encoding="utf-8-sig"))
    copy = next(ast.literal_eval(node.value) for node in tree.body if isinstance(node, ast.Assign)
                and any(isinstance(target, ast.Name) and target.id == "TEXT" for target in node.targets))
    settings.configure(SECRET_KEY="isolated-onboarding-preview", STATIC_URL="assets/", INSTALLED_APPS=[])
    django.setup()
    engine = Engine(libraries={"static": "django.templatetags.static"})
    template_path = agent / "templates/agent/remote_controller.html"
    template = engine.from_string(template_path.read_text(encoding="utf-8"))
    output.mkdir(parents=True)
    fingerprints = {str(template_path.relative_to(root)): hashlib.sha256(template_path.read_bytes()).hexdigest(),
                    str(source.relative_to(root)): hashlib.sha256(source.read_bytes()).hexdigest()}
    for name in ("ui_tokens.css", "remote_controller.css", "dialog_theme.css"):
        asset = agent / "static/agent/css" / name
        destination = output / "assets/agent/css" / name
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(asset, destination)
        fingerprints[str(asset.relative_to(root))] = hashlib.sha256(asset.read_bytes()).hexdigest()
    fixtures = [("disabled", "angela", False), ("enabled", "alice", True),
                ("escaped", '<script>window.untrustedAccount=true</script>', False)]
    pages = []
    for name, username, enabled in fixtures:
        context = Context({"copy": copy,
                           "request": SimpleNamespace(user=SimpleNamespace(get_username=lambda value=username: value)),
                           "profile": SimpleNamespace(enabled=enabled), "service_ready": True,
                           "service_label": copy["ready"], "csrf_token": "preview-only-no-server",
                           "STATIC_VERSION": "source-preview"})
        with patch("django.urls.reverse", return_value="#preview-no-server"):
            html = template.render(context)
        # Django prefixes a relative STATIC_URL with its root URL. This preview
        # is a file:// document, so keep the copied assets beside that document.
        html = html.replace('href="/assets/agent/css/', 'href="assets/agent/css/')
        html = html.replace("<body>", '<body><aside role="note" style="padding:8px 18px;background:#102f2b;color:#edf2f7">'
                            'Isolated source-template preview · no live account or server · '
                            'Google sign-in and device connection are not exercised here.</aside>', 1)
        path = output / (name + ".html")
        path.write_text(html, encoding="utf-8")
        pages.append({"state": name, "username": username, "enabled": enabled, "url": path.as_uri()})
    manifest = {"edition_root": str(root), "language": copy["language"], "pages": pages,
                "expected_copy": {key: copy[key] for key in ("website_steps", "website_one", "website_three", "website_identity", "website_transport")},
                "source_sha256": fingerprints,
                "scope": "Actual Django template and CSS, isolated account-state fixtures; not installed or Google acceptance"}
    (output / "manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({"preview": str(output), "language": copy["language"], "pages": len(pages)}), flush=True)


if __name__ == "__main__":
    main()

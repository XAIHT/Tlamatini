# Developer workflow is not product UX

> Latest released version: **[v1.102.0-beta.1](../../docs/changes/2026-12-05-v1.102.0-beta.1.md)**.


Angela clarified this on 2026-09-27: she is the developer using this machine;
the worldwide audience for her products is distinct. Apply sound product and
engineering judgment. Do not turn her development diagnostics or preferences
into end-user requirements.

Her visible-command/test/browser rule governs development and verification.
The direct chat Whisperer is an internal product service: no extra console,
no focus activation and no visibility gate. Keep recording state in chat and
diagnostics in the main console/log. The normal application console remains.

The microphone beside Send starts Whisperer directly, gates capture, recognizes
and sends through the existing form. It replaced the VOICE COMMANDS catalog
section, removed in v1.96.1. Contract: docs/chat-microphone-design.md.

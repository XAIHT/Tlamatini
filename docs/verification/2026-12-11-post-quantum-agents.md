<!-- Tlamatini — created by Angela López Mendoza · @angelahack1 -->
# Post-quantum agent verification · 11–12 December 2026

**All 18 Agentic Control Panel checks passed in each edition.** The English run finished on 11 December and the Spanish run on 12 December, Mexico City time. Both ran in visible Chrome against isolated source installations, with real agent processes and no mocked transports. Both exited with code 0 and reported no browser errors.

## What the panel verified

- All six [post-quantum agents](../post-quantum-agents.md) appeared in the palette and saved their settings. Undo restored a deleted KyberVerifSign node and its configuration.
- Parametrizer displayed all 17 output fields. A saved and reopened flow retained its four connections and mapped `public_key_path` from KyberKeyGen to `recipient_public_key_path` on KyberEncryptor.
- KyberEncryptor created a CMS AuthEnvelopedData file with ML-KEM-1024, HKDF-SHA256, AES-256-KW and AES-256-GCM. KyberDecryptor recovered the original bytes. The certificate-based round trip also passed. Altering the ciphertext produced no plaintext file.
- KyberSigner and KyberVerifSign verified a detached ML-DSA-87 signature with a public key and rejected modified content. A bare key yielded a valid signature without CA trust. KyberCertIssuer issued a root and separate signing and encryption certificates. Verification trusted the signing certificate when given the root explicitly. The tests left the system trust store unchanged.

Both runs recorded the same SHA-256 digest for the recovered file, `f106a4fef5fc35f5c820cdf884b3fe1076170e4251747b75db14adeb5f04ca4a`. Each repository stores the per-check results and screenshot names in `Temp/pqc-agents-visible/summary.json`.

## Live chat on 12 December

The browser test used an isolated account, synthetic files and the configured Ollama cloud model `deepseek-v4.1-flash:cloud`. It checked the six catalog entries, both key types, a 293-byte encryption round trip, a detached signature, verification with the public key and creation of a private root. Each check requires a successful new agent run with matching parameters, its structured result and a visible success row in Exec Report.

In the first English run, three requests needed a retry because the model inserted prose between quoted paths. The agents refused the incomplete requests without writing output. The six new wrappers now preserve complete assignments through both parameter parsing and literal path extraction. The regression suite covers the English and Spanish wording and checks that unknown settings still fail.

Earlier server starts reported applying the application's usual Windows power, NVIDIA and Ollama settings. The two test launchers now set `TLAMATINI_SKIP_GPU_PERF=1` in the child server environment to skip that step. Normal application startup retains the existing behavior.

The final runs completed all seven requests in each language with one successful operation per request and no retries. The per-run reports are in `Temp/pqc-chat-visible/run-1797092471682544400/summary.json` for English and `Temp/pqc-chat-visible/run-1797092185289638600/summary.json` for Spanish. The English rerun also confirmed the server skipped host tuning.

## Source checks

| Check | English | Spanish |
|---|---|---|
| Final selected Django regression suite | 138/138 | 138/138 |
| Native cryptography, Windows DPAPI and portable agent copies | 40/40 | 40/40 |
| Earlier integration, migration and documentation check | 33/33 | 33/33 |
| Frontend tests for the six agents, including the two distinct KeyGen styles | 8/8 | 8/8 |
| Isolated migrations, model consistency, runtime files, self-modification and self-update | Passed | Passed |
| Live model chat and Exec Report | 7/7 | 7/7 |
| Source migration and one agent, tool and demo per name | 0227 · 6/6 | 0229 · 6/6 |
| Ruff on changed Python files | 38/38 | 38/38 |
| ESLint, JavaScript parsing and Git whitespace check with Windows line endings | Passed | Passed |

The suites overlap. An earlier broader run passed 132 of 132 tests in English and 131 of 132 in Spanish. The failing assertion expected `NEW FILES` in a Spanish preview that displayed `ARCHIVOS NUEVOS`. The corrected integration and documentation suite passed in both editions.

The certificate tests caught a mismatch between the signed and outer X.509 algorithm identifiers. The engine now requires ML-DSA-87 with absent parameters in both locations. Tests cover malformed leaf and root certificates even when the raw signature is mathematically valid.

The final regression records are in `Temp/pqc-regressions/1797092796095307200/results.json` for English and `Temp/pqc-regressions/1797092845043714300/results.json` for Spanish. All six stages returned zero in each edition. The source database checks used read-only queries after migration. The local `*-source-catalog.log`, `*-targeted-quality.json`, `*-final-ruff.log` and `*-final-whitespace-exit.txt` files record the results. The Git check used `git -c core.whitespace=cr-at-eol diff --check` to recognize CRLF without changing repository settings.

## Remaining limitations

The broader Node suite had four unrelated canvas text-decoding failures in each edition because the test double lacks `editor.inspect`. Repository-wide Python lint also flagged unrelated imports or multiple statements on one line in `test_remote_mobile_views.py`, `test_remote_response_files.py` and `scripts/verify_latexer_spacing.py`.

Local evidence includes the edition-specific `*-final-crypto.log`, `*-resumed-integration.log` and `*-final-node.log` files under `C:/Development/XAIHT/outputs/pqc-agents-20261211`. The earlier regression records are under `Temp/pqc-regressions/1797018629328690200` in English and `Temp/pqc-regressions/1797018817896923100` in Spanish. This verification covers source installations. It establishes no installer acceptance, third-party interoperability, FIPS 140 validation or CNSA compliance.

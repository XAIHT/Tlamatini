<!-- Tlamatini — created by Angela López Mendoza · @angelahack1 -->
# Tlamatini post-quantum agents

[Migrating direct tool calls in 2.0.0](../docs/changes/2026-12-12-v2.0.0.md).

Both editions use the same native cryptographic engine. Generate an ML-KEM-1024 key pair for encryption and decryption. Generate a separate ML-DSA-87 pair for signing and verification. The chat model can request these operations. The agents perform them locally.

Use the Agentic Control Panel for visual workflows, Multi-Turn for chat requests or the local stdio connector for individual calls. The [tool name table](../TLAMATINI_MCP.md#post-quantum-files-and-signatures) maps each agent to both interfaces. Pass file paths only. The configuration and paths can appear in reports or in the client’s request history.

Search the [Catalog of Prompts](prompt-catalog.md) for `Kyber` to find cards **132–137** in the order below. Check the operation, paths and any `private_key_ref` returned by KyberKeyGen before sending the draft. Keep private keys and passphrases out of chat.

| Agent | Function |
|---|---|
| **KyberKeyGen** | Generates an ML-KEM-1024 or ML-DSA-87 key pair. Returns paths to the public PEM and protected private PKCS#8 files. |
| **KyberEncryptor** | Encrypts a file in standard CMS AuthEnvelopedData using ML-KEM-1024, HKDF-SHA256, AES-256-KW and AES-256-GCM. Refuses an existing output. |
| **KyberDecryptor** | Uses the protected ML-KEM-1024 private key to decrypt a CMS file. Writes the recovered bytes to a new file only after authentication succeeds. |
| **KyberSigner** | Creates a detached ML-DSA-87 signature in CMS format. The signer can include a certificate. The private key stays out of logs. |
| **KyberVerifSign** | Verifies a detached CMS ML-DSA-87 signature and reports signature validity separately from trust in an explicitly supplied CA. It does not modify files. |
| **KyberCertIssuer** | Creates a private ML-DSA-87 CA or issues X.509 certificates for ML-DSA or ML-KEM keys. Checks issuer identity, validity and key usage. |

## Formats and protection

- Both algorithms meet NIST category 5 parameters. ML-KEM-1024 (FIPS 203) uses a 1,568-byte public key, a 1,568-byte encapsulation and a 32-byte shared secret. ML-DSA-87 (FIPS 204) uses a 2,592-byte public key and a 4,627-byte signature. PEM, DER and CMS add metadata.
- Public keys use PEM SubjectPublicKeyInfo. Windows DPAPI protects each DER PKCS#8 private key for the current account. Keep the `.p8.dpapi` file on the originating machine and use it under that account. Private key seeds differ in size from the expanded keys in FIPS.
- CMS AuthEnvelopedData supports one recipient here, using KEMRecipientInfo (RFC 9629) and ML-KEM (RFC 9936). ML-KEM-1024 and HKDF-SHA256 derive the key used by AES-256-KW to wrap the content key. AES-256-GCM encrypts the content with a 12-byte nonce and a 16-byte tag. This implementation makes no claim of CNSA 2.0 compliance or FIPS 140 validation.
- In detached CMS SignedData (RFC 9882), pure ML-DSA-87 with an empty context signs the DER attributes, including the SHA-512 digest of the content. Keep the original file. If the signature omits the certificate, supply `public_key_path` for verification.
- ML-DSA-87 signs X.509 v3 certificates (RFC 9881 and RFC 9935). The private root has `pathLenConstraint=0` and directly issues ML-DSA-87 signing certificates or ML-KEM-1024 certificates for `keyEncipherment`. The verifier rejects EKU restrictions and unknown critical extensions. The agents leave the Windows trust store unchanged, skip public enrollment and perform no OCSP or CRL checks.
- `trusted=true` requires an explicit CA in `trusted_ca_path` and a certificate that meets its constraints. A valid signature (`signature_valid=true`) alone cannot establish identity or revocation status.
- Choose a new output path for each run. The agents refuse to overwrite files. They process CMS in memory with a limit set by `max_input_bytes` (64 MiB of content by default).

### Opening an older flow

In saved workflows, the historical labels `Kyber-KeyGen` and `kyber_keygen` refer to **LegacyBufferKeys** (`legacybufferkeys`). Keep that generator paired with Kyber-Cipher and Kyber-DeCipher. Renaming a step does not convert the key or buffer format. Legacy logs can contain private keys or plaintext. For new files select **KyberKeyGen** (`kyberkeygen`) and use the protected key references described below.

## Configuration

Use absolute local paths such as `C:/PQC/message.bin`. Network shares, mapped network drives and wildcards are rejected. Choose a fresh output name even when retrying. Each template also has `source_agents: []` and `target_agents: []` for flow connections. The values below are template defaults. Fill the required paths before starting a run.

`max_input_bytes` accepts integers from 1 to the displayed default. The limit applies to the original file for encryption, signing and verification (64 MiB), and to the entire CMS envelope for decryption (65 MiB). The detached signature has a separate 1 MiB limit. Key files are limited to 64 KiB each and certificates to 128 KiB each.

### KyberKeyGen

Set `output_dir` and choose `ML-KEM-1024` or `ML-DSA-87`. Start `key_label` with an ASCII letter or digit. The remaining characters may also include `_` and `-`, up to 64 characters in total. A label of `signer` creates `signer.public.pem` and `signer.private.p8.dpapi` together. Use the returned `public_key_path` and `private_key_ref`.

```yaml
key_type: "ML-KEM-1024"
output_dir: ""
key_label: "key"
```

### KyberEncryptor

Set `input_path`, `output_path` and exactly one recipient source. Use `recipient_public_key_path` for a known ML-KEM-1024 public key, or `recipient_certificate_path` for a key-encipherment certificate. Only the certificate mode accepts `trusted_ca_path`. The output is a DER-encoded CMS envelope.

```yaml
input_path: ""
recipient_public_key_path: ""
recipient_certificate_path: ""
trusted_ca_path: ""
output_path: ""
max_input_bytes: 67108864
```

### KyberDecryptor

Set `input_path` to the CMS envelope, `private_key_ref` to the recipient’s protected ML-KEM-1024 file and `output_path` to a new destination. A failed authentication produces no plaintext file. Successful decryption alone does not identify the sender.

```yaml
input_path: ""
private_key_ref: ""
output_path: ""
max_input_bytes: 68157440
```

### KyberSigner

Use the original `input_path`, the protected ML-DSA-87 `private_key_ref` and a new `output_path` for the detached DER-encoded CMS signature. Include `signer_certificate_path` to embed the leaf certificate matching this key. Keep the original bytes unchanged for verification.

```yaml
input_path: ""
private_key_ref: ""
signer_certificate_path: ""
output_path: ""
max_input_bytes: 67108864
```

### KyberVerifSign

Provide `input_path` and `signature_path`. Supply `public_key_path` when the signature omits the certificate. If supplied alongside an embedded certificate, the public key must match it. To check the issuing CA, require an embedded certificate and set `trusted_ca_path` to a root you already trust.

```yaml
input_path: ""
signature_path: ""
public_key_path: ""
trusted_ca_path: ""
max_input_bytes: 67108864
```

### KyberCertIssuer

Both actions require an ML-DSA-87 `issuer_private_key_ref`, `common_name` (1–64 characters) and a new PEM `output_path`. Optional `organization` accepts up to 64 characters. Use two uppercase letters for `country`. Each alternative-name list accepts up to 32 entries of 1–253 printable ASCII characters without spaces. `validity_days` accepts 1–3650. A leaf cannot outlive its CA.

```yaml
action: "issue"
subject_public_key_path: ""
issuer_private_key_ref: ""
issuer_certificate_path: ""
common_name: ""
organization: ""
country: ""
validity_days: 365
dns_names: []
email_addresses: []
output_path: ""
```

## Example with three independent key pairs

Use a local folder such as `C:/PQC` containing `message.bin`. The table uses filenames relative to that folder for readability. Enter the full absolute path in every file field. For a local demonstration, perform the private key operations under the Windows account that generated each key.

| Step | Operation and settings | Expected result |
|---|---|---|
| 1 | Run KyberKeyGen three times with `output_dir=C:/PQC`. Use label `recipient` for ML-KEM-1024 and labels `signer` and `root` for ML-DSA-87. | Three `.public.pem` files and three `.private.p8.dpapi` files. |
| 2 | KyberCertIssuer with `action=self_signed_ca`, `issuer_private_key_ref=root.private.p8.dpapi`, `common_name=Local Root`, `validity_days=730`. Leave the issuer certificate and subject public key empty. | Set `output_path=root.pem`. |
| 3 | KyberCertIssuer with `action=issue`, the same issuer key, `issuer_certificate_path=root.pem`, `subject_public_key_path=signer.public.pem`, `common_name=Signer`, `validity_days=365`. | Set `output_path=signer.pem`. |
| 4 | KyberSigner · `input_path=message.bin`, `private_key_ref=signer.private.p8.dpapi`, `signer_certificate_path=signer.pem`, `output_path=message.p7s` | `status=created` |
| 5 | KyberVerifSign · `input_path=message.bin`, `signature_path=message.p7s`, `trusted_ca_path=root.pem` | `success=true`, `signature_valid=true`, `trusted=true` |
| 6 | KyberEncryptor · `input_path=message.bin`, `recipient_public_key_path=recipient.public.pem`, `output_path=message.cms` | `status=created`, `trusted=false` |
| 7 | KyberDecryptor · `input_path=message.cms`, `private_key_ref=recipient.private.p8.dpapi`, `output_path=recovered.bin` | `recovered.bin` matches the original byte for byte. |

To use an encryption certificate, repeat step 3 with `subject_public_key_path=recipient.public.pem`, `common_name=Recipient` and `output_path=recipient.pem`. In step 6 leave `recipient_public_key_path` empty, supply `recipient_certificate_path=recipient.pem` and `trusted_ca_path=root.pem`, and choose a new output filename.

## Parametrizer and flows

Each agent emits a single result block, for example `INI_SECTION_KYBERSIGNER<<<` through `>>>END_SECTION_KYBERSIGNER`. Unused text fields are empty. Flags default to `false`, `bytes_processed` to `0` and `trust_status` to `not_evaluated`. No block contains private key material, shared secrets or plaintext. Downstream agents may still run after a refusal. Check `success` before consuming any path.

The 17 fields are `status`, `success`, `operation`, `algorithm`, `output_path`, `public_key_path`, `private_key_ref`, `certificate_path`, `key_id`, `signature_valid`, `trusted`, `trust_status`, `bytes_processed`, `sha256`, `message`, `recipient_key_id`, `certificate_serial`.

**Starter → KyberKeyGen → Parametrizer → KyberEncryptor → Ender**

Set the input and output paths on KyberEncryptor. In Parametrizer map `public_key_path` to `recipient_public_key_path`. Save and reopen the `.flw` to check the connections and mapping. To decrypt, use the same pair’s `private_key_ref` and the encryptor’s `output_path`.

## How to read verification results

| Situation | Result | Decision |
|---|---|---|
| Known key, no certificate | `success=true`, `signature_valid=true`, `trusted=false` | The signature matches the supplied key. Confirm its owner separately. |
| Embedded certificate, no root supplied | `signature_valid=true`, `trust_status=not_evaluated` | No issuer trust decision was requested. |
| Matching explicit root | `success=true`, `signature_valid=true`, `trusted=true` | Direct trust passed. Revocation and the expected signer’s name remain separate checks. |
| Incorrect root or a root requested without a signer certificate | `success=false`, `trusted=false`, possibly `signature_valid=true` | Reject the operation even if the mathematical signature passed. |
| Changed original or damaged signature | `success=false`, `signature_valid=false` | Stop. Check the file, signature and key before retrying. |

`status=created` reports a newly written artifact. Verification uses `valid` or `invalid`. Other failures report `refused` or `error`. Inspect `message` for details. The `sha256` field covers the new output for encryption, decryption, signing and issuance. Verification hashes the **original file**. Key generation returns `key_id`, a SHA-256 digest of the DER public key representation.

## Repeatable verification

See the [verification results for 11–12 December 2026](verification/2026-12-11-post-quantum-agents.md) for both language editions.

The permanent tests in `Tlamatini/agent/test_pqc_crypto.py` exercise the real engine and malformed inputs. `Tlamatini/agent/test_pqc_lifecycle.py` checks real agent processes. `Tlamatini/agent/test_pqc_integration.py` and `Tlamatini/agent/test_pqc_surface_documentation.py` cover the catalog, field mappings, package contents and documentation.

From a verified visible console, run `scripts/run_pqc_regressions.py` against an isolated database. Use `scripts/sync_pqc_backend.py --check` to compare the six copies of the KyberKeyGen engine.

```powershell
.\python\python.exe scripts/sync_pqc_backend.py --check
.\python\python.exe scripts/run_pqc_regressions.py
```

Run `scripts/pqc_agents_visible.py` to exercise the panel in visible Chrome with an isolated installation and database. Confirm visibility using the Shoter screenshots. The suite checks the palette, six dialogs, connections, undo, saved `.flw` files, Parametrizer and cryptographic operations. See `Temp/pqc-agents-visible` for results.

The agent directory and source inventory include the templates and their adjacent `pqc_backend.py` files. `build.py` checks the bundled Python modules for ML-KEM, ML-DSA, X.509 and CMS. Verifying the packaged application requires a separate build and installation.

`scripts/pqc_chat_visible.py` checks all six chat tools with a real model and Exec Report enabled. Its seven prompts exercise both key types and the five remaining agents. It compares the report tables with `ChatAgentRun` rows, runtime settings, INI results and output files. A mismatch returns a nonzero exit code.

After the panel suite, replace `<id>` with the identifier of its isolated runtime. `--start-server` uses that runtime and its separate `CONFIG_PATH`, `PYTHON_HOME` and `PYTHONNOUSERSITE=1`. It refuses occupied ports, restores discovery registration only when the test instance wrote it, and stops only its own server and recorded descendants. Without this option the test attaches to an existing isolated server on port 8001 and leaves it running.

```powershell
$env:PYTHONNOUSERSITE = "1"
.\python\python.exe scripts/pqc_chat_visible.py --start-server --runtime "Temp/pqc-agents-visible/runtime-<id>" --credentials "Temp/pqc-agents-visible/login.json" --timeout 600 --hold 10
```

Run from the checkout root in a verified foreground console. In `Temp/pqc-chat-visible`, inspect `console-waiting.png` and `browser-waiting.png` before creating `console.confirmed` and `browser.confirmed` respectively. Keep `login.json` private. Review `latest-run.json` and the corresponding `run-<id>` directory. The daily `.claude` and `.gemini` questions check answer text separately.

### Importing an older workflow

Run `.\python\python.exe -u scripts/pqc_agents_visible.py --names-only` for the
focused Chrome test. Use `Temp/pqc-generator-names` for the console and browser
visibility checks. The test loads both key generators, saves a separate copy
and reopens it. It never generates a legacy key. The original file stays unchanged.

Run `.\python\python.exe scripts/check_pqc_documentation.py` after rebuilding the
application summary, slides and architecture atlas. The inventory and coverage
results are in `Temp/pqc-documentation/audit.json`.

## Normative sources

- [FIPS 203](https://csrc.nist.gov/pubs/fips/203/final)
- [FIPS 204](https://csrc.nist.gov/pubs/fips/204/final)
- [RFC 9629](https://www.rfc-editor.org/rfc/rfc9629.html)
- [RFC 9881](https://www.rfc-editor.org/rfc/rfc9881.html)
- [RFC 9882](https://www.rfc-editor.org/rfc/rfc9882.html)
- [RFC 9935](https://www.rfc-editor.org/rfc/rfc9935.html)
- [RFC 9936](https://www.rfc-editor.org/rfc/rfc9936.html)

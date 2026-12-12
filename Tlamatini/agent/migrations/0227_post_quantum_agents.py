# Tlamatini Author Banner — Created by Angela López Mendoza · @angelahack1
"""Seed six standardized PQC agents, matching tools and safe catalog examples.

Keeps legacy Kyber agents distinct. Appends identities without renumbering any
existing row and respects Compact mode. Reverse removes only these named seeds.
"""
from django.db import migrations


AGENTS = ("KyberKeyGen", "KyberEncryptor", "KyberDecryptor", "KyberSigner", "KyberVerifSign", "KyberCertIssuer")

PROMPTS = (
    (141, (
        "Tlamatini, run the **KyberKeyGen key-pair demo**.\n"
        "[[ absolute output directory -- REQUIRED ]]\n"
        "If this value is unfilled, ask me for it before running. Use chat_agent_kyberkeygen with "
        "key_type='ML-KEM-1024', key_label='demo_recipient' and output_dir set to that directory. "
        "Create new files only; if either file exists, report the refusal and ask for a new label. "
        "Report the algorithm, public_key_path, private_key_ref and key_id returned by the tool. Do "
        "not print, read into chat or copy private-key bytes. The DPAPI reference belongs to the "
        "current Windows account. Tick Multi-Turn and Exec report. End with END-RESPONSE."
    )),
    (145, (
        "Tlamatini, run the **KyberEncryptor file-encryption demo**.\n"
        "[[ existing absolute input file -- REQUIRED ]]\n"
        "[[ recipient ML-KEM-1024 public PEM path returned by KyberKeyGen -- REQUIRED ]]\n"
        "[[ new absolute output CMS file -- REQUIRED ]]\n"
        "Ask for any unfilled value before running. Use chat_agent_kyberencryptor with input_path, "
        "recipient_public_key_path and output_path set to those three paths. Do not substitute the "
        "legacy Kyber-Cipher tool. Verify the returned status and report output_path, algorithm, "
        "recipient_key_id and bytes_processed. Do not print file contents or shared secrets. Do not "
        "overwrite existing files. Tick Multi-Turn and Exec report. End with END-RESPONSE."
    )),
    (146, (
        "Tlamatini, run the **KyberDecryptor authenticated-decryption demo**.\n"
        "[[ existing absolute CMS envelope path -- REQUIRED ]]\n"
        "[[ matching private_key_ref returned by KyberKeyGen -- REQUIRED ]]\n"
        "[[ new absolute plaintext output path -- REQUIRED ]]\n"
        "Ask for any unfilled value before running. Use chat_agent_kyberdecryptor with input_path, "
        "private_key_ref and output_path set to those values. Do not ask for private-key bytes. "
        "Report whether authentication succeeded, output_path, bytes_processed and sha256 from the "
        "actual result. A rejected or altered envelope must not create plaintext output. Never place "
        "plaintext in the chat or overwrite an existing file. Tick Multi-Turn and Exec report. End "
        "with END-RESPONSE."
    )),
    (143, (
        "Tlamatini, run the **KyberSigner detached-signature demo**.\n"
        "[[ existing absolute input file -- REQUIRED ]]\n"
        "[[ ML-DSA-87 private_key_ref returned by KyberKeyGen -- REQUIRED ]]\n"
        "[[ new absolute CMS signature path -- REQUIRED ]]\n"
        "Ask for any unfilled value before running. Use chat_agent_kybersigner with input_path, "
        "private_key_ref and output_path. Use the returned public_key_path from the same ML-DSA-87 "
        "key generation later for verification. ML-KEM keys cannot sign. Report status, algorithm, "
        "output_path and key_id; never private-key bytes. Do not overwrite existing signatures. Tick "
        "Multi-Turn and Exec report. End with END-RESPONSE."
    )),
    (144, (
        "Tlamatini, run the **KyberVerifSign verification demo**.\n"
        "[[ existing absolute original file -- REQUIRED ]]\n"
        "[[ existing detached CMS signature path -- REQUIRED ]]\n"
        "[[ matching ML-DSA-87 public PEM path -- REQUIRED ]]\n"
        "Ask for any unfilled value before running. Use chat_agent_kyberverifsign with input_path, "
        "signature_path and public_key_path. Report signature_valid, trusted and trust_status "
        "separately exactly as returned. A valid signature alone does not prove the signer's identity "
        "or a trusted certification chain. This demo is read-only. Do not claim trust from the "
        "filename or from successful parsing. Tick Multi-Turn and Exec report. End with END-RESPONSE."
    )),
    (142, (
        "Tlamatini, run the **KyberCertIssuer local-CA demo**.\n"
        "Ask for both unfilled path values below before running. Use an ML-DSA-87 private_key_ref returned by KyberKeyGen; never ask for private-key bytes.\n"
        "The root's public key is derived from that private-key reference. Leave subject_public_key_path and issuer_certificate_path empty for self_signed_ca.\n"
        "The certificate is signed with ML-DSA-87 and has CA path length zero. Report certificate_path, certificate_serial and algorithm from the actual result.\n"
        "Do not install it in any trust store, claim public trust, print private-key bytes or overwrite files. Tick Multi-Turn and Exec report. End with END-RESPONSE.\n"
        "Use chat_agent_kybercertissuer with these exact assignments:\n"
        "action='self_signed_ca', issuer_private_key_ref='[[ ML-DSA-87 private_key_ref returned by KyberKeyGen -- REQUIRED ]]', common_name='Local PQC Demo CA', validity_days=30, output_path='[[ new absolute root certificate path -- REQUIRED ]]'"
    )),
)


def seed(apps, schema_editor):
    compact = apps.get_model("agent", "CompactState").objects.filter(pk=1, active=True).exists()
    for model in ("Agent", "Tool"):
        table = apps.get_model("agent", model)
        prefix = model.lower()
        primary_key = "id" + model
        for agent in AGENTS:
            label = agent if model == "Agent" else "Chat-Agent-" + agent
            if table.objects.filter(**{prefix + "Description": label}).exists():
                continue
            number = (table.objects.order_by("-" + primary_key).values_list(primary_key, flat=True).first() or 0) + 1
            table.objects.create(**{
                primary_key: number,
                prefix + "Name": f"{prefix}-{number}",
                prefix + "Description": label,
                prefix + "Content": "false" if compact else "true",
            })
    prompts = apps.get_model("agent", "Prompt")
    for rank, content in PROMPTS:
        if prompts.objects.filter(promptContent=content).exists():
            continue
        number = (prompts.objects.order_by("-idPrompt").values_list("idPrompt", flat=True).first() or 0) + 1
        prompts.objects.create(idPrompt=number, promptName=f"prompt-{number}",
                               promptContent=content, category="security_recon", sort_rank=rank)


def unseed(apps, schema_editor):
    apps.get_model("agent", "Agent").objects.filter(agentDescription__in=AGENTS).delete()
    apps.get_model("agent", "Tool").objects.filter(
        toolDescription__in=["Chat-Agent-" + name for name in AGENTS],
    ).delete()
    apps.get_model("agent", "Prompt").objects.filter(
        promptContent__in=[content for _, content in PROMPTS],
    ).delete()


class Migration(migrations.Migration):
    dependencies = [("agent", "0226_hide_voice_commands_section")]
    operations = [migrations.RunPython(seed, unseed)]

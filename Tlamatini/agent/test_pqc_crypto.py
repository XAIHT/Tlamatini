# Tlamatini Author Banner — Created by Angela López Mendoza · @angelahack1
r"""Persistent tests for the six standard post-quantum agent operations.

Run from the Tlamatini directory in a verified visible foreground console::

    ..\python\python.exe -m unittest agent.test_pqc_crypto -v

These tests execute the real ML-KEM, ML-DSA, CMS, X.509 and Windows DPAPI
backends. They do not mock cryptography or create files in the user profile.
Cross-edition tests run when the sibling checkout is present. They do not
claim interoperability with an untested external vendor.
"""

import hashlib
import importlib.util
import json
import os
import shutil
import sys
import tempfile
import unittest
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

from asn1crypto import algos, cms, core, keys
from asn1crypto import x509 as asn1x509
from cryptography import x509
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import mldsa, mlkem
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from cryptography.hazmat.primitives.keywrap import aes_key_unwrap


REPO_ROOT = Path(__file__).resolve().parents[2]
AGENTS_ROOT = REPO_ROOT / "Tlamatini" / "agent" / "agents"
BACKEND_PATH = AGENTS_ROOT / "kyberkeygen" / "pqc_backend.py"
AGENT_TYPES = (
    "kyberkeygen", "kyberencryptor", "kyberdecryptor", "kybersigner",
    "kyberverifsign", "kybercertissuer",
)
ML_KEM_1024_OID = "2.16.840.1.101.3.4.4.3"
ML_DSA_87_OID = "2.16.840.1.101.3.4.3.19"
HKDF_SHA256_OID = "1.2.840.113549.1.9.16.3.28"
AES256_WRAP_OID = "2.16.840.1.101.3.4.1.45"
AES256_GCM_OID = "2.16.840.1.101.3.4.1.46"


class KEMRecipientInfoForTest(core.Sequence):
    """Independent RFC 9629 schema, not imported from the implementation."""
    _fields = [
        ("version", cms.CMSVersion), ("rid", cms.RecipientIdentifier),
        ("kem", algos.AlgorithmIdentifier), ("kemct", core.OctetString),
        ("kdf", algos.AlgorithmIdentifier), ("kek_length", core.Integer),
        ("ukm", core.OctetString, {"explicit": 0, "optional": True}),
        ("wrap", cms.KeyEncryptionAlgorithm), ("encrypted_key", core.OctetString),
    ]


def unprotect_test_key(reference):
    """Use Windows itself to inspect the documented persistent private format."""
    import win32crypt

    blob = Path(reference).read_bytes()
    magic = b"TLAMATINI-PQC-DPAPI-1\x00"
    if not blob.startswith(magic):
        raise ValueError("Unexpected protected private-key format")
    _, pkcs8 = win32crypt.CryptUnprotectData(
        blob[len(magic):], b"Tlamatini PQC protected PKCS8 v1", None, None, 1
    )
    return serialization.load_der_private_key(pkcs8, password=None)


def load_backend(path=BACKEND_PATH):
    """Import a fresh, standalone pool copy without importing Django."""
    name = "_tlamatini_pqc_test_" + uuid.uuid4().hex
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot import PQC backend from {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    try:
        spec.loader.exec_module(module)
    finally:
        sys.modules.pop(name, None)
    return module


def scratch_root():
    """Explicit application-owned scratch; never tempfile's profile default."""
    path = REPO_ROOT / "Temp" / "pqc-tests"
    profile = os.environ.get("USERPROFILE")
    if profile and path.resolve().is_relative_to(Path(profile).resolve()):
        raise RuntimeError("PQC test scratch must be outside Windows user profiles")
    path.mkdir(parents=True, exist_ok=True)
    return path


class PQCPoolCarriageTests(unittest.TestCase):
    def test_each_agent_carries_identical_standalone_backend(self):
        expected = BACKEND_PATH.read_bytes()
        for agent_type in AGENT_TYPES:
            with self.subTest(agent=agent_type):
                self.assertEqual(
                    (AGENTS_ROOT / agent_type / "pqc_backend.py").read_bytes(),
                    expected,
                )


@unittest.skipUnless(os.name == "nt", "Private-key custody uses Windows DPAPI")
class PQCCryptoTests(unittest.TestCase):
    def setUp(self):
        self._temporary = tempfile.TemporaryDirectory(
            prefix="case-", dir=scratch_root()
        )
        self.addCleanup(self._temporary.cleanup)
        self.work = Path(self._temporary.name)
        self.backend = load_backend()
        self.payload = self.work / "message.bin"
        self.payload.write_bytes(b"Tlamatini PQC\x00\xff\r\n" + bytes(range(256)) * 17)

    def run_ok(self, operation, **config):
        result = self.backend.execute(operation, config)
        self.assertIsInstance(result, dict)
        self.assertIs(result.get("success"), True, result)
        self.assertEqual(result.get("operation"), operation)
        return result

    def run_bad(self, operation, **config):
        result = self.backend.execute(operation, config)
        self.assertIsInstance(result, dict)
        self.assertIs(result.get("success"), False, result)
        self.assertNotIn("BEGIN PRIVATE KEY", json.dumps(result))
        self.assertNotIn("Traceback (most recent call last)", json.dumps(result))
        return result

    def key(self, key_type="ML-KEM-1024", label=None):
        return self.run_ok(
            "keygen", key_type=key_type, output_dir=str(self.work),
            key_label=label or "key-" + uuid.uuid4().hex,
        )

    def ca(self, label="root"):
        key = self.key("ML-DSA-87", label)
        path = self.work / f"{label}.cert.pem"
        self.run_ok(
            "certify", action="self_signed_ca",
            issuer_private_key_ref=key["private_key_ref"],
            common_name="Tlamatini PQC Test Root", organization="Test Only",
            country="MX", validity_days=365, output_path=str(path),
        )
        return key, path

    def leaf(self, key, ca_key, ca_path, label="leaf", **extra):
        path = self.work / f"{label}.cert.pem"
        config = {
            "action": "issue", "subject_public_key_path": key["public_key_path"],
            "issuer_private_key_ref": ca_key["private_key_ref"],
            "issuer_certificate_path": str(ca_path), "common_name": label,
            "validity_days": 30, "output_path": str(path),
        }
        config.update(extra)
        self.run_ok("certify", **config)
        return path

    def encrypt(self, key=None, output="cipher.cms", **extra):
        key = key or self.key()
        path = self.work / output
        config = {
            "input_path": str(self.payload),
            "recipient_public_key_path": key["public_key_path"],
            "output_path": str(path),
        }
        config.update(extra)
        self.run_ok("encrypt", **config)
        return key, path

    def sign(self, key=None, output="signature.cms", **extra):
        key = key or self.key("ML-DSA-87")
        path = self.work / output
        config = {
            "input_path": str(self.payload), "private_key_ref": key["private_key_ref"],
            "output_path": str(path),
        }
        config.update(extra)
        self.run_ok("sign", **config)
        return key, path

    def verify(self, key, signature_path, **extra):
        config = {
            "input_path": str(self.payload), "signature_path": str(signature_path),
            "public_key_path": key["public_key_path"],
        }
        config.update(extra)
        return self.backend.execute("verify", config)

    def write_cms(self, value, name="modified.cms"):
        path = self.work / name
        path.write_bytes(value.dump(force=True))
        return path

    def crafted_recipient_certificate(self, key, ca_key, ca_path, *, expired=False,
                                      critical=False, eku=False, subject_key_id=None):
        """Build a real signed negative fixture outside the code under test."""
        issuer = x509.load_pem_x509_certificate(ca_path.read_bytes())
        subject_key = serialization.load_pem_public_key(Path(key["public_key_path"]).read_bytes())
        is_kem = isinstance(subject_key, mlkem.MLKEM1024PublicKey)
        now = datetime.now(timezone.utc)
        start = now - timedelta(days=2) if expired else issuer.not_valid_before_utc
        end = now - timedelta(days=1) if expired else now + timedelta(days=7)
        builder = (
            x509.CertificateBuilder()
            .subject_name(x509.Name([x509.NameAttribute(x509.NameOID.COMMON_NAME, "Negative fixture")]))
            .issuer_name(issuer.subject).public_key(subject_key)
            .serial_number(x509.random_serial_number())
            .not_valid_before(start).not_valid_after(end)
            .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
            .add_extension(x509.KeyUsage(
                digital_signature=not is_kem, content_commitment=False, key_encipherment=is_kem,
                data_encipherment=False, key_agreement=False, key_cert_sign=False,
                crl_sign=False, encipher_only=False, decipher_only=False,
            ), critical=True)
            .add_extension(x509.SubjectKeyIdentifier(
                bytes.fromhex(key["key_id"]) if subject_key_id is None else subject_key_id
            ), critical=False)
            .add_extension(x509.AuthorityKeyIdentifier(
                issuer.extensions.get_extension_for_class(x509.SubjectKeyIdentifier).value.digest,
                None, None,
            ), critical=False)
        )
        if critical:
            builder = builder.add_extension(
                x509.UnrecognizedExtension(x509.ObjectIdentifier("1.3.6.1.4.1.55555.987.1"), b"\x05\x00"),
                critical=True,
            )
        if eku:
            builder = builder.add_extension(
                x509.ExtendedKeyUsage([x509.ExtendedKeyUsageOID.SERVER_AUTH]), critical=False
            )
        certificate = builder.sign(unprotect_test_key(ca_key["private_key_ref"]), algorithm=None)
        certificate.verify_directly_issued_by(issuer)
        path = self.work / (uuid.uuid4().hex + ".cert.pem")
        path.write_bytes(certificate.public_bytes(serialization.Encoding.PEM))
        return path

    def test_keygen_real_algorithms_standard_spki_and_protected_private_custody(self):
        for key_type, key_class, length in (
            ("ML-KEM-1024", mlkem.MLKEM1024PublicKey, 1568),
            ("ML-DSA-87", mldsa.MLDSA87PublicKey, 2592),
        ):
            with self.subTest(key_type=key_type):
                result = self.key(key_type)
                public_data = Path(result["public_key_path"]).read_bytes()
                public = serialization.load_pem_public_key(public_data)
                self.assertIsInstance(public, key_class)
                self.assertEqual(len(public.public_bytes_raw()), length)
                protected = Path(result["private_key_ref"]).read_bytes()
                self.assertTrue(protected)
                self.assertNotIn(b"PRIVATE KEY", protected)
                with self.assertRaises((ValueError, TypeError)):
                    serialization.load_der_private_key(protected, password=None)
                private = unprotect_test_key(result["private_key_ref"])
                self.assertEqual(private.public_key().public_bytes_raw(), public.public_bytes_raw())
                self.assertNotIn(private.private_bytes_raw().hex(), json.dumps(result))
                exported = json.dumps(result).lower()
                for forbidden in ("private_key_pem", "private_key_hex", "shared_secret", "seed_hex"):
                    self.assertNotIn(forbidden, exported)

    def test_key_generation_is_random_and_never_overwrites_existing_keys(self):
        first = self.key(label="same")
        before = {p: Path(first[p]).read_bytes() for p in ("public_key_path", "private_key_ref")}
        second = self.key(label="another")
        self.assertNotEqual(first["key_id"], second["key_id"])
        self.run_bad("keygen", key_type="ML-KEM-1024", output_dir=str(self.work), key_label="same")
        for name, data in before.items():
            self.assertEqual(Path(first[name]).read_bytes(), data)

    def test_encrypt_decrypt_round_trip_binary_and_empty_files(self):
        for content in (self.payload.read_bytes(), b""):
            with self.subTest(length=len(content)):
                self.payload.write_bytes(content)
                key, encrypted = self.encrypt(output=uuid.uuid4().hex + ".cms")
                output = self.work / (uuid.uuid4().hex + ".plain")
                self.run_ok("decrypt", input_path=str(encrypted), private_key_ref=key["private_key_ref"], output_path=str(output))
                self.assertEqual(output.read_bytes(), content)

    def test_envelope_has_standard_cms_algorithms_and_parameter_lengths(self):
        _, encrypted = self.encrypt()
        value = cms.ContentInfo.load(encrypted.read_bytes(), strict=True)
        self.assertEqual(value["content_type"].native, "authenticated_enveloped_data")
        envelope = value["content"]
        self.assertEqual(envelope["version"].native, "v0")
        self.assertEqual(len(envelope["mac"].native), 16)
        self.assertEqual(len(envelope["recipient_infos"]), 1)
        recipient = envelope["recipient_infos"][0]
        self.assertEqual(recipient.name, "ori")
        self.assertEqual(recipient.chosen["ori_type"].dotted, "1.2.840.113549.1.9.16.13.3")
        fields = core.Sequence.load(recipient.chosen["ori_value"].dump(), strict=True)
        self.assertEqual(fields[0].native, 0)
        self.assertEqual(fields[2][0].dotted, ML_KEM_1024_OID)
        self.assertEqual(len(fields[2]), 1)
        self.assertEqual(len(fields[3].native), 1568)
        self.assertEqual(fields[4][0].dotted, HKDF_SHA256_OID)
        self.assertEqual(len(fields[4]), 1)
        self.assertEqual(fields[5].native, 32)
        wrap_index = 6 if len(fields) == 8 else 7
        self.assertEqual(fields[wrap_index][0].dotted, AES256_WRAP_OID)
        self.assertEqual(len(fields[wrap_index]), 1)
        self.assertEqual(len(fields[wrap_index + 1].native), 40)
        algorithm = envelope["auth_encrypted_content_info"]["content_encryption_algorithm"]
        self.assertEqual(algorithm["algorithm"].dotted, AES256_GCM_OID)
        params = core.Sequence.load(algorithm["parameters"].dump())
        self.assertEqual(len(params[0].native), 12)
        self.assertEqual(params[1].native, 16)

    def test_same_plaintext_encrypted_twice_has_fresh_random_material(self):
        key, first = self.encrypt(output="first.cms")
        _, second = self.encrypt(key, output="second.cms")
        self.assertNotEqual(first.read_bytes(), second.read_bytes())

    def test_generated_cms_decrypts_with_independent_native_operations(self):
        key, encrypted = self.encrypt()
        envelope = cms.ContentInfo.load(encrypted.read_bytes(), strict=True)["content"]
        recipient = KEMRecipientInfoForTest.load(
            envelope["recipient_infos"][0].chosen["ori_value"].dump(), strict=True
        )
        private = unprotect_test_key(key["private_key_ref"])
        shared = private.decapsulate(recipient["kemct"].native)
        # RFC 9629 OtherInfo: AES-256-KW AlgorithmIdentifier + INTEGER 32.
        other_info_der = bytes.fromhex("3010300b060960864801650304012d020120")
        kek = HKDF(algorithm=hashes.SHA256(), length=32, salt=b"", info=other_info_der).derive(shared)
        cek = aes_key_unwrap(kek, recipient["encrypted_key"].native)
        content = envelope["auth_encrypted_content_info"]
        gcm_parameters = core.Sequence.load(content["content_encryption_algorithm"]["parameters"].dump())
        cleartext = AESGCM(cek).decrypt(
            gcm_parameters[0].native,
            content["encrypted_content"].native + envelope["mac"].native,
            None,
        )
        self.assertEqual(cleartext, self.payload.read_bytes())

    def test_kdf_matches_published_rfc9936_appendix_c_fixture(self):
        # Published vector: https://www.rfc-editor.org/rfc/rfc9936.html#appendix-C.1
        # This checks the production KDF helper against independent expected bytes.
        shared = bytes.fromhex("7DF12D412AE299A24FDE6D7C3BB8E3194C80AD3C733DCF2775E09FE8BEDB86D8")
        wrap = cms.KeyEncryptionAlgorithm({"algorithm": "aes128_wrap", "parameters": None})
        kek = self.backend._kek(shared, wrap, length=16)
        self.assertEqual(kek.hex(), "cf453a3e2bae0a78701b8206c185a008")
        wrapped_cek = bytes.fromhex("C050E4392F9C14DD0AC2220203F317D701F94F9DD92778F5")
        self.assertEqual(aes_key_unwrap(kek, wrapped_cek).hex(), "c5153005588269a0a59f3c01943fdd56")

    def test_decrypt_wrong_key_and_modified_tag_never_publish_plaintext(self):
        key, encrypted = self.encrypt()
        wrong = self.key()
        output = self.work / "must-not-exist.bin"
        self.run_bad("decrypt", input_path=str(encrypted), private_key_ref=wrong["private_key_ref"], output_path=str(output))
        self.assertFalse(output.exists())
        value = cms.ContentInfo.load(encrypted.read_bytes())
        mac = value["content"]["mac"].native
        value["content"]["mac"] = bytes([mac[0] ^ 1]) + mac[1:]
        changed = self.write_cms(value)
        self.run_bad("decrypt", input_path=str(changed), private_key_ref=key["private_key_ref"], output_path=str(output))
        self.assertFalse(output.exists())

    def test_modified_ciphertext_never_publishes_plaintext(self):
        key, encrypted = self.encrypt()
        value = cms.ContentInfo.load(encrypted.read_bytes())
        info = value["content"]["auth_encrypted_content_info"]
        data = info["encrypted_content"].native
        info["encrypted_content"] = bytes([data[0] ^ 1]) + data[1:]
        changed = self.write_cms(value)
        output = self.work / "not-plaintext.bin"
        self.run_bad("decrypt", input_path=str(changed), private_key_ref=key["private_key_ref"], output_path=str(output))
        self.assertFalse(output.exists())

    def test_decrypt_rejects_truncation_trailing_bytes_and_oversize_input(self):
        key, encrypted = self.encrypt()
        original = encrypted.read_bytes()
        length_octets = original[1] & 0x7F
        self.assertTrue(original[1] & 0x80)
        noncanonical = original[:1] + bytes([0x80 | (length_octets + 1)]) + b"\x00" + original[2:]
        for changed in (original[:-1], original[:20], original + b"trailing", noncanonical):
            with self.subTest(length=len(changed)):
                malformed = self.work / "malformed.cms"
                malformed.write_bytes(changed)
                output = self.work / "not-created.bin"
                self.run_bad("decrypt", input_path=str(malformed), private_key_ref=key["private_key_ref"], output_path=str(output))
                self.assertFalse(output.exists())
        self.run_bad("decrypt", input_path=str(encrypted), private_key_ref=key["private_key_ref"], output_path=str(self.work / "size.bin"), max_input_bytes=8)

    def test_oversized_recipient_metadata_is_rejected_before_recursive_der_walk(self):
        key, encrypted = self.encrypt()
        value = cms.ContentInfo.load(encrypted.read_bytes())
        recipient = value["content"]["recipient_infos"][0]
        value["content"]["recipient_infos"] = [recipient] * 8
        malformed = self.write_cms(value, "many-recipients.cms")
        output = self.work / "metadata-must-not-decrypt.bin"
        result = self.run_bad(
            "decrypt", input_path=str(malformed), private_key_ref=key["private_key_ref"],
            output_path=str(output),
        )
        self.assertIn("recipient metadata exceeds", result["message"])
        self.assertFalse(output.exists())

    def test_recipient_identifier_is_bounded_and_not_reported_as_verified_identity(self):
        key, encrypted = self.encrypt()
        for identifier in (b"", b"x" * 65, b"different-certificate-ski"):
            value = cms.ContentInfo.load(encrypted.read_bytes())
            other = value["content"]["recipient_infos"][0].chosen
            recipient = KEMRecipientInfoForTest.load(other["ori_value"].dump())
            recipient["rid"] = cms.RecipientIdentifier(name="subject_key_identifier", value=identifier)
            other["ori_value"] = recipient
            modified = self.write_cms(value, "changed-recipient.cms")
            output = self.work / "recipient-metadata.bin"
            with self.subTest(length=len(identifier)):
                config = {"input_path": str(modified), "private_key_ref": key["private_key_ref"], "output_path": str(output)}
                if 1 <= len(identifier) <= 64:
                    result = self.run_ok("decrypt", **config)
                    self.assertEqual(result["recipient_key_id"], key["key_id"])
                    self.assertEqual(output.read_bytes(), self.payload.read_bytes())
                else:
                    result = self.run_bad("decrypt", **config)
                    self.assertIn("subject key identifier", result["message"])
                    self.assertFalse(output.exists())

    def test_signature_verifies_natively_and_has_required_standard_attributes(self):
        key, signature = self.sign()
        value = cms.ContentInfo.load(signature.read_bytes(), strict=True)
        self.assertEqual(value["content_type"].native, "signed_data")
        signed = value["content"]
        self.assertIsNone(signed["encap_content_info"]["content"].native)
        signer = signed["signer_infos"][0]
        self.assertEqual(signer["signature_algorithm"]["algorithm"].dotted, ML_DSA_87_OID)
        self.assertIsNone(signer["signature_algorithm"]["parameters"].native)
        self.assertEqual(signer["digest_algorithm"]["algorithm"].native, "sha512")
        self.assertIsNone(signer["digest_algorithm"]["parameters"].native)
        # Count DER elements: NULL.native is also None, so native alone is insufficient.
        self.assertEqual(len(core.Sequence.load(signer["digest_algorithm"].dump())), 1)
        attrs = signer["signed_attrs"]
        by_type = {attribute["type"].native: attribute["values"] for attribute in attrs}
        self.assertEqual(by_type["content_type"][0].native, "data")
        self.assertEqual(by_type["message_digest"][0].native, hashlib.sha512(self.payload.read_bytes()).digest())
        signed_bytes = attrs.untag().dump(force=True)
        self.assertEqual(signed_bytes[0], 0x31)
        public = serialization.load_pem_public_key(Path(key["public_key_path"]).read_bytes())
        self.assertEqual(len(signer["signature"].native), 4627)
        public.verify(signer["signature"].native, signed_bytes)
        with self.assertRaises(InvalidSignature):
            public.verify(signer["signature"].native, signed_bytes, b"wrong-context")
        result = self.verify(key, signature)
        self.assertIs(result["success"], True, result)
        self.assertIs(result["signature_valid"], True)
        self.assertIs(result["trusted"], False)

    def test_signature_detects_content_change_wrong_key_and_signature_change(self):
        key, signature = self.sign()
        original = self.payload.read_bytes()
        self.payload.write_bytes(original + b"changed")
        self.assertFalse(self.verify(key, signature)["success"])
        self.payload.write_bytes(original)
        wrong = self.key("ML-DSA-87")
        self.assertFalse(self.verify(wrong, signature)["success"])
        value = cms.ContentInfo.load(signature.read_bytes())
        signer = value["content"]["signer_infos"][0]
        sig = signer["signature"].native
        signer["signature"] = sig[:-1] + bytes([sig[-1] ^ 1])
        self.assertFalse(self.verify(key, self.write_cms(value))["success"])

    def test_signature_rejects_duplicate_digest_and_missing_content_type(self):
        key, signature = self.sign()
        private = unprotect_test_key(key["private_key_ref"])
        for duplicate in (True, False):
            value = cms.ContentInfo.load(signature.read_bytes())
            signer = value["content"]["signer_infos"][0]
            attrs = list(signer["signed_attrs"])
            if duplicate:
                attrs.append(next(a for a in attrs if a["type"].native == "message_digest"))
            else:
                attrs = [a for a in attrs if a["type"].native != "content_type"]
            signer["signed_attrs"] = cms.CMSAttributes(attrs)
            signed_bytes = signer["signed_attrs"].untag().dump(force=True)
            signer["signature"] = private.sign(signed_bytes)
            private.public_key().verify(signer["signature"].native, signed_bytes)
            with self.subTest(duplicate=duplicate):
                self.assertFalse(self.verify(key, self.write_cms(value))["success"])

    def test_signature_rejects_algorithm_substitution_and_trailing_data(self):
        key, signature = self.sign()
        value = cms.ContentInfo.load(signature.read_bytes())
        value["content"]["signer_infos"][0]["signature_algorithm"]["algorithm"] = "2.16.840.1.101.3.4.3.18"
        self.assertFalse(self.verify(key, self.write_cms(value))["success"])
        trailing = self.work / "trailing.cms"
        trailing.write_bytes(signature.read_bytes() + b"\x00")
        self.assertFalse(self.verify(key, trailing)["success"])

    def test_signature_metadata_is_bounded_before_recursive_der_walk(self):
        ca_key, ca_path = self.ca()
        key = self.key("ML-DSA-87")
        certificate = self.leaf(key, ca_key, ca_path)
        _, signature = self.sign(key, signer_certificate_path=str(certificate))
        schema = self.backend._signed_content_info_type()
        for kind in ("certificate", "signer", "digest"):
            value = schema.load(signature.read_bytes())
            signed = value["content"]
            if kind == "certificate":
                signed["certificates"] = [signed["certificates"][0]] * 8
            elif kind == "signer":
                signed["signer_infos"][0]["signature"] = b"x" * 17000
            else:
                signed["digest_algorithms"] = [signed["digest_algorithms"][0]] * 100
            malformed = self.write_cms(value, f"oversized-{kind}.cms")
            with self.subTest(kind=kind):
                result = self.verify(key, malformed)
                self.assertFalse(result["success"])
                self.assertIn(f"{kind} metadata exceeds", result["message"])

    def test_signer_identifier_cannot_expand_into_unbounded_output(self):
        key, signature = self.sign()
        for identifier in (b"", b"x" * 65):
            value = cms.ContentInfo.load(signature.read_bytes())
            value["content"]["signer_infos"][0]["sid"] = cms.SignerIdentifier(
                name="subject_key_identifier", value=identifier
            )
            result = self.verify(key, self.write_cms(value, "invalid-signer-id.cms"))
            self.assertFalse(result["success"])
            self.assertIn("subject key identifier", result["message"])

    def test_x509_ca_and_both_leaf_algorithms_are_native_and_correctly_scoped(self):
        ca_key, ca_path = self.ca()
        ca = x509.load_pem_x509_certificate(ca_path.read_bytes())
        self.assertIsInstance(ca.public_key(), mldsa.MLDSA87PublicKey)
        self.assertEqual(ca.signature_algorithm_oid.dotted_string, ML_DSA_87_OID)
        self.assertTrue(ca.extensions.get_extension_for_class(x509.BasicConstraints).value.ca)
        self.assertEqual(ca.extensions.get_extension_for_class(x509.BasicConstraints).value.path_length, 0)
        ca.verify_directly_issued_by(ca)
        for kind in ("ML-KEM-1024", "ML-DSA-87"):
            with self.subTest(kind=kind):
                key = self.key(kind)
                path = self.leaf(key, ca_key, ca_path, label=kind)
                cert = x509.load_pem_x509_certificate(path.read_bytes())
                cert.verify_directly_issued_by(ca)
                self.assertFalse(cert.extensions.get_extension_for_class(x509.BasicConstraints).value.ca)
                usage = cert.extensions.get_extension_for_class(x509.KeyUsage).value
                self.assertEqual(usage.key_encipherment, kind == "ML-KEM-1024")
                self.assertEqual(usage.digital_signature, kind == "ML-DSA-87")
                self.assertFalse(usage.key_cert_sign)
                self.assertLessEqual(cert.not_valid_after_utc, ca.not_valid_after_utc)

    def test_certificate_signatures_need_an_explicit_correct_trust_anchor(self):
        ca_key, ca_path = self.ca()
        key = self.key("ML-DSA-87")
        leaf = self.leaf(key, ca_key, ca_path)
        _, signature = self.sign(key, signer_certificate_path=str(leaf))
        result = self.run_ok("verify", input_path=str(self.payload), signature_path=str(signature))
        self.assertIs(result["signature_valid"], True)
        self.assertIs(result["trusted"], False)
        trusted = self.run_ok("verify", input_path=str(self.payload), signature_path=str(signature), trusted_ca_path=str(ca_path))
        self.assertIs(trusted["trusted"], True)
        _, wrong_ca = self.ca("other-root")
        invalid = self.backend.execute("verify", {"input_path": str(self.payload), "signature_path": str(signature), "trusted_ca_path": str(wrong_ca)})
        self.assertIs(invalid["trusted"], False)

    def test_embedded_pq_certificate_does_not_mutate_global_asn1_schemas(self):
        original_content_specs = dict(cms.ContentInfo._oid_specs)
        original_key_callbacks = dict(keys.PublicKeyInfo._spec_callbacks)
        ca_key, ca_path = self.ca()
        key = self.key("ML-DSA-87")
        certificate = self.leaf(key, ca_key, ca_path)
        _, signature = self.sign(key, signer_certificate_path=str(certificate))
        result = self.verify(key, signature, trusted_ca_path=str(ca_path))
        self.assertTrue(result["success"], result)
        self.assertEqual(cms.ContentInfo._oid_specs, original_content_specs)
        self.assertEqual(keys.PublicKeyInfo._spec_callbacks, original_key_callbacks)

    def test_noncanonical_embedded_certificate_is_rejected_before_verification(self):
        ca_key, ca_path = self.ca()
        key = self.key("ML-DSA-87")
        certificate = self.leaf(key, ca_key, ca_path)
        _, signature = self.sign(key, signer_certificate_path=str(certificate))
        schema = self.backend._signed_content_info_type()
        container = schema.load(signature.read_bytes(), strict=True)
        certificates = container["content"]["certificates"]
        original = certificates[0].chosen
        encoded = original.dump()
        length_octets = encoded[1] & 0x7F
        self.assertTrue(encoded[1] & 0x80)
        noncanonical = encoded[:1] + bytes([0x80 | (length_octets + 1)]) + b"\x00" + encoded[2:]
        certificates[0] = type(certificates[0])(
            name="certificate", value=type(original).load(noncanonical, strict=True)
        )
        malformed = container.dump()
        self.assertIn(noncanonical, malformed)
        with self.assertRaises(self.backend.Refusal):
            self.backend._parse_der(malformed, schema)
        path = self.work / "noncanonical-certificate.cms"
        path.write_bytes(malformed)
        self.assertFalse(self.verify(key, path)["success"])

    def test_certificate_recipient_round_trip_with_explicit_trust(self):
        ca_key, ca_path = self.ca()
        key = self.key()
        leaf = self.leaf(key, ca_key, ca_path)
        encrypted = self.work / "cert-encrypted.cms"
        self.run_ok("encrypt", input_path=str(self.payload), recipient_certificate_path=str(leaf), trusted_ca_path=str(ca_path), output_path=str(encrypted))
        output = self.work / "cert-decrypted.bin"
        self.run_ok("decrypt", input_path=str(encrypted), private_key_ref=key["private_key_ref"], output_path=str(output))
        self.assertEqual(output.read_bytes(), self.payload.read_bytes())

    def _certificate_algorithm_fixture(self, certificate_path, issuer_key, mode, name):
        """Keep a valid raw signature while making X.509 identifiers invalid."""
        source = x509.load_pem_x509_certificate(certificate_path.read_bytes())
        certificate = asn1x509.Certificate.load(source.public_bytes(serialization.Encoding.DER))
        private = unprotect_test_key(issuer_key["private_key_ref"])
        if mode == "outer_null":
            certificate["signature_algorithm"]["parameters"] = core.Null()
            self.assertEqual(certificate["signature_algorithm"]["parameters"].dump(), b"\x05\x00")
            self.assertEqual(certificate["tbs_certificate"].dump(), source.tbs_certificate_bytes)
        else:
            certificate["tbs_certificate"]["signature"] = algos.SignedDigestAlgorithm({
                "algorithm": "2.16.840.1.101.3.4.3.18", "parameters": None,
            })
            certificate["signature_value"] = private.sign(certificate["tbs_certificate"].dump())
            self.assertNotEqual(
                certificate["tbs_certificate"]["signature"]["algorithm"].dotted,
                certificate["signature_algorithm"]["algorithm"].dotted,
            )
        # The refusal must come from certificate policy or the native X.509
        # parser, rather than an accidentally corrupted mathematical signature.
        private.public_key().verify(
            certificate["signature_value"].native, certificate["tbs_certificate"].dump(),
        )
        path = self.work / (name + ".cert.der")
        path.write_bytes(certificate.dump())
        return path

    def test_certificate_trust_rejects_outer_ml_dsa_null_parameters(self):
        ca_key, ca_path = self.ca()
        recipient = self.key()
        leaf = self.leaf(recipient, ca_key, ca_path)
        for role, source in (("leaf", leaf), ("root", ca_path)):
            with self.subTest(role=role):
                malformed = self._certificate_algorithm_fixture(source, ca_key, "outer_null", role)
                output = self.work / (role + "-null-parameters.cms")
                result = self.run_bad(
                    "encrypt", input_path=str(self.payload),
                    recipient_certificate_path=str(malformed if role == "leaf" else leaf),
                    trusted_ca_path=str(malformed if role == "root" else ca_path),
                    output_path=str(output),
                )
                self.assertIs(result["trusted"], False)
                self.assertFalse(output.exists())

    def test_certificate_trust_rejects_inner_outer_algorithm_mismatch(self):
        ca_key, ca_path = self.ca()
        recipient = self.key()
        leaf = self.leaf(recipient, ca_key, ca_path)
        for role, source in (("leaf", leaf), ("root", ca_path)):
            with self.subTest(role=role):
                malformed = self._certificate_algorithm_fixture(source, ca_key, "inner_mismatch", role)
                output = self.work / (role + "-algorithm-mismatch.cms")
                result = self.run_bad(
                    "encrypt", input_path=str(self.payload),
                    recipient_certificate_path=str(malformed if role == "leaf" else leaf),
                    trusted_ca_path=str(malformed if role == "root" else ca_path),
                    output_path=str(output),
                )
                self.assertIs(result["trusted"], False)
                self.assertFalse(output.exists())

    def test_expired_and_unknown_critical_certificates_are_rejected(self):
        ca_key, ca_path = self.ca()
        recipient = self.key()
        for options in ({"expired": True}, {"critical": True}):
            with self.subTest(options=options):
                certificate = self.crafted_recipient_certificate(recipient, ca_key, ca_path, **options)
                output = self.work / "untrusted.cms"
                self.run_bad(
                    "encrypt", input_path=str(self.payload), recipient_certificate_path=str(certificate),
                    trusted_ca_path=str(ca_path), output_path=str(output),
                )
                self.assertFalse(output.exists())

    def test_noncritical_server_auth_eku_cannot_authorize_application_signatures(self):
        ca_key, ca_path = self.ca()
        key = self.key("ML-DSA-87")
        certificate = self.crafted_recipient_certificate(key, ca_key, ca_path, eku=True)
        output = self.work / "wrong-purpose.cms"
        result = self.run_bad(
            "sign", input_path=str(self.payload), private_key_ref=key["private_key_ref"],
            signer_certificate_path=str(certificate), output_path=str(output),
        )
        self.assertIn("Extended key usage", result["message"])
        self.assertFalse(output.exists())

    def test_certificate_subject_key_identifiers_are_bounded(self):
        ca_key, ca_path = self.ca()
        key = self.key()
        certificate = self.crafted_recipient_certificate(key, ca_key, ca_path, subject_key_id=b"x" * 65)
        output = self.work / "oversized-certificate-id.cms"
        result = self.run_bad(
            "encrypt", input_path=str(self.payload), recipient_certificate_path=str(certificate),
            trusted_ca_path=str(ca_path), output_path=str(output),
        )
        self.assertIn("subject key identifier", result["message"])
        self.assertFalse(output.exists())

    def test_certificate_issue_rejects_mismatched_issuer_and_kem_as_ca(self):
        _, ca_path = self.ca()
        wrong = self.key("ML-DSA-87")
        subject = self.key()
        output = self.work / "invalid-cert.pem"
        self.run_bad("certify", action="issue", subject_public_key_path=subject["public_key_path"], issuer_private_key_ref=wrong["private_key_ref"], issuer_certificate_path=str(ca_path), common_name="Invalid", output_path=str(output))
        self.assertFalse(output.exists())
        self.run_bad("certify", action="self_signed_ca", subject_public_key_path=subject["public_key_path"], issuer_private_key_ref=subject["private_key_ref"], common_name="Invalid KEM CA", output_path=str(output))
        self.assertFalse(output.exists())

    def test_leaf_certificate_cannot_be_used_as_an_issuing_ca(self):
        ca_key, ca_path = self.ca()
        unauthorized = self.key("ML-DSA-87")
        leaf = self.leaf(unauthorized, ca_key, ca_path)
        subject = self.key()
        output = self.work / "unauthorized-issuance.pem"
        self.run_bad(
            "certify", action="issue", subject_public_key_path=subject["public_key_path"],
            issuer_private_key_ref=unauthorized["private_key_ref"],
            issuer_certificate_path=str(leaf), common_name="Must fail",
            output_path=str(output),
        )
        self.assertFalse(output.exists())

    def test_signing_rejects_a_certificate_for_another_key(self):
        ca_key, ca_path = self.ca()
        key = self.key("ML-DSA-87")
        other = self.key("ML-DSA-87")
        certificate = self.leaf(other, ca_key, ca_path)
        output = self.work / "invalid-signature.cms"
        self.run_bad("sign", input_path=str(self.payload), private_key_ref=key["private_key_ref"], signer_certificate_path=str(certificate), output_path=str(output))
        self.assertFalse(output.exists())

    def test_wrong_key_algorithms_are_rejected(self):
        kem = self.key()
        dsa = self.key("ML-DSA-87")
        self.run_bad("sign", input_path=str(self.payload), private_key_ref=kem["private_key_ref"], output_path=str(self.work / "bad-sign.cms"))
        self.run_bad("encrypt", input_path=str(self.payload), recipient_public_key_path=dsa["public_key_path"], output_path=str(self.work / "bad-encrypt.cms"))
        self.run_bad("keygen", key_type="CRYSTALS-Kyber-1024", output_dir=str(self.work), key_label="legacy")

    def test_all_writers_refuse_overwrite_and_preserve_existing_content(self):
        kem, encrypted = self.encrypt()
        dsa, _ = self.sign()
        sentinel = self.work / "existing.bin"
        sentinel.write_bytes(b"Do not overwrite me")
        operations = (
            ("encrypt", {"input_path": str(self.payload), "recipient_public_key_path": kem["public_key_path"]}),
            ("decrypt", {"input_path": str(encrypted), "private_key_ref": kem["private_key_ref"]}),
            ("sign", {"input_path": str(self.payload), "private_key_ref": dsa["private_key_ref"]}),
            ("certify", {"action": "self_signed_ca", "issuer_private_key_ref": dsa["private_key_ref"], "common_name": "No Overwrite"}),
        )
        for operation, config in operations:
            with self.subTest(operation=operation):
                self.run_bad(operation, **config, output_path=str(sentinel))
                self.assertEqual(sentinel.read_bytes(), b"Do not overwrite me")

    def test_input_size_limits_prevent_output_creation(self):
        kem = self.key()
        dsa = self.key("ML-DSA-87")
        for operation, key_argument in (
            ("encrypt", {"recipient_public_key_path": kem["public_key_path"]}),
            ("sign", {"private_key_ref": dsa["private_key_ref"]}),
        ):
            output = self.work / f"too-large-{operation}.cms"
            with self.subTest(operation=operation):
                self.run_bad(operation, input_path=str(self.payload), output_path=str(output), max_input_bytes=1, **key_argument)
                self.assertFalse(output.exists())

    def test_size_limits_reject_fractional_and_noninteger_values(self):
        for value in (1.5, 2.0, True, "1.5", None, float("inf"), float("nan")):
            with self.subTest(value=value), self.assertRaises(self.backend.Refusal):
                self.backend._limit({"max_input_bytes": value})
        self.assertEqual(self.backend._limit({"max_input_bytes": "128"}), 128)
        self.assertEqual(self.backend._limit({"max_input_bytes": 128}), 128)
        key = self.key()
        output = self.work / "fractional-limit.cms"
        self.run_bad(
            "encrypt", input_path=str(self.payload), recipient_public_key_path=key["public_key_path"],
            output_path=str(output), max_input_bytes=len(self.payload.read_bytes()) + 0.5,
        )
        self.assertFalse(output.exists())

    def test_malformed_configuration_and_missing_paths_are_reported(self):
        for operation in ("keygen", "encrypt", "decrypt", "sign", "verify", "certify", "unknown"):
            with self.subTest(operation=operation):
                self.run_bad(operation)
        self.run_bad("keygen", key_type="ML-KEM-1024", output_dir=str(self.work), key_label="../outside")

    def test_corrupted_private_store_is_rejected_without_output_or_key_disclosure(self):
        key = self.key("ML-DSA-87")
        path = Path(key["private_key_ref"])
        raw = path.read_bytes()
        path.write_bytes(raw[: max(1, len(raw) // 2)])
        output = self.work / "not-signed.cms"
        self.run_bad("sign", input_path=str(self.payload), private_key_ref=str(path), output_path=str(output))
        self.assertFalse(output.exists())

    def test_fresh_import_and_copied_pool_can_reopen_persistent_keys(self):
        kem, encrypted = self.encrypt()
        dsa, signature = self.sign()
        pool = self.work / "isolated-pool"
        pool.mkdir()
        copied = pool / "pqc_backend.py"
        shutil.copyfile(BACKEND_PATH, copied)
        fresh = load_backend(copied)
        output = self.work / "after-restart.bin"
        result = fresh.execute("decrypt", {"input_path": str(encrypted), "private_key_ref": kem["private_key_ref"], "output_path": str(output)})
        self.assertTrue(result["success"], result)
        self.assertEqual(output.read_bytes(), self.payload.read_bytes())
        result = fresh.execute("verify", {"input_path": str(self.payload), "signature_path": str(signature), "public_key_path": dsa["public_key_path"]})
        self.assertTrue(result["signature_valid"], result)

    def test_english_spanish_exchange_cms_in_both_directions(self):
        sibling_name = "Tlamatini-Spanish" if REPO_ROOT.name == "Tlamatini" else "Tlamatini"
        sibling_path = REPO_ROOT.parent / sibling_name / "Tlamatini" / "agent" / "agents" / "kyberkeygen" / "pqc_backend.py"
        if not sibling_path.is_file():
            self.skipTest("Sibling edition checkout is not available")
        other = load_backend(sibling_path)
        key, encrypted = self.encrypt()
        output = self.work / "other-edition.bin"
        result = other.execute("decrypt", {"input_path": str(encrypted), "private_key_ref": key["private_key_ref"], "output_path": str(output)})
        self.assertTrue(result["success"], result)
        self.assertEqual(output.read_bytes(), self.payload.read_bytes())
        signer = self.key("ML-DSA-87")
        signature = self.work / "other-edition.cms"
        result = other.execute("sign", {"input_path": str(self.payload), "private_key_ref": signer["private_key_ref"], "output_path": str(signature)})
        self.assertTrue(result["success"], result)
        self.assertTrue(self.verify(signer, signature)["signature_valid"])


if __name__ == "__main__":
    unittest.main(verbosity=2)

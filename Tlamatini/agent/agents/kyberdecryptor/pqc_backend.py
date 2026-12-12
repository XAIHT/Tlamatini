# Tlamatini — Created by Angela López Mendoza · @angelahack1
# Tlamatini Author Banner — do not remove
"""Native post-quantum operations for the six portable Kyber agents.

Cryptographic primitives belong to cryptography/OpenSSL, never this module.
CMS structures follow RFC 9629/9936 and RFC 9882. Keys/certificates use
SPKI/PKCS#8 and RFC 9881/9935. Private PKCS#8 is protected with Windows DPAPI;
only references and public metadata cross the agent's structured-output boundary.
This exact file is carried as a flat sibling in each portable agent template.
"""
from __future__ import annotations

import hashlib
import hmac
import os
import re
from datetime import datetime, timedelta, timezone
from functools import lru_cache
from pathlib import Path

OUTPUT_FIELDS = (
    'status', 'success', 'operation', 'algorithm', 'output_path',
    'public_key_path', 'private_key_ref', 'certificate_path', 'key_id',
    'signature_valid', 'trusted', 'trust_status', 'bytes_processed',
    'sha256', 'message', 'recipient_key_id', 'certificate_serial',
)
MLKEM = '2.16.840.1.101.3.4.4.3'
MLDSA = '2.16.840.1.101.3.4.3.19'
SHA512 = '2.16.840.1.101.3.4.2.3'
HKDF256 = '1.2.840.113549.1.9.16.3.28'
AES256KW = '2.16.840.1.101.3.4.1.45'
AES256GCM = '2.16.840.1.101.3.4.1.46'
KEM_ORI = '1.2.840.113549.1.9.16.13.3'
DATA = '1.2.840.113549.1.7.1'
KEY_MAGIC = b'TLAMATINI-PQC-DPAPI-1\x00'
KEY_ENTROPY = b'Tlamatini PQC protected PKCS8 v1'
MAX_FILE = 64 * 1024 * 1024
MAX_CONTAINER = MAX_FILE + 1024 * 1024


class Refusal(ValueError):
    """A safe, user-readable validation error containing no input contents."""


def _deps():
    # Lazy imports keep a missing carried dependency an ordinary agent result.
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import mlkem, mldsa
    return x509, hashes, serialization, mlkem, mldsa


def _cms_types():
    from asn1crypto import algos, cms, core

    class KEMRecipientInfo(core.Sequence):
        _fields = [
            ('version', cms.CMSVersion), ('rid', cms.RecipientIdentifier),
            ('kem', algos.AlgorithmIdentifier), ('kemct', core.OctetString),
            ('kdf', algos.AlgorithmIdentifier), ('kek_length', core.Integer),
            ('ukm', core.OctetString, {'explicit': 0, 'optional': True}),
            ('wrap', cms.KeyEncryptionAlgorithm), ('encrypted_key', core.OctetString),
        ]

    class OtherInfo(core.Sequence):
        _fields = [
            ('wrap', cms.KeyEncryptionAlgorithm), ('kek_length', core.Integer),
            ('ukm', core.OctetString, {'explicit': 0, 'optional': True}),
        ]

    class GCMParameters(core.Sequence):
        _fields = [('nonce', core.OctetString),
                   ('icvlen', core.Integer, {'default': 12})]

    return cms, algos, KEMRecipientInfo, OtherInfo, GCMParameters


@lru_cache(maxsize=1)
def _signed_content_info_type():
    """Extend only this parser's X.509 schema with opaque PQ public-key bits.

    asn1crypto 1.5.1 predates ML-DSA/ML-KEM and otherwise cannot recursively
    DER-normalize a CMS certificate containing either key. Local subclasses
    preserve full certificate DER checking without mutating process-global
    ASN.1 maps or treating the certificate as an unvalidated opaque blob.
    Cryptography still parses and validates the actual keys and certificates.
    """
    from asn1crypto import cms, core, keys, x509 as asn1x509

    class PQPublicKeyInfo(keys.PublicKeyInfo):
        _fields = list(keys.PublicKeyInfo._fields)

        def _public_key_spec(self):
            if self['algorithm']['algorithm'].dotted in (MLKEM, MLDSA):
                return core.OctetBitString, None
            return super()._public_key_spec()

        _spec_callbacks = {'public_key': _public_key_spec}

    class PQTbsCertificate(asn1x509.TbsCertificate):
        _fields = [
            (name, PQPublicKeyInfo, *options) if name == 'subject_public_key_info'
            else (name, field_type, *options)
            for name, field_type, *options in asn1x509.TbsCertificate._fields
        ]

    class PQCertificate(asn1x509.Certificate):
        _fields = [
            ('tbs_certificate', PQTbsCertificate),
            *asn1x509.Certificate._fields[1:],
        ]

    class PQCertificateChoices(cms.CertificateChoices):
        _alternatives = [('certificate', PQCertificate), *cms.CertificateChoices._alternatives[1:]]

    class PQCertificateSet(cms.CertificateSet):
        _child_spec = PQCertificateChoices

    class PQSignedData(cms.SignedData):
        _fields = [
            (name, PQCertificateSet, *options) if name == 'certificates'
            else (name, field_type, *options)
            for name, field_type, *options in cms.SignedData._fields
        ]

    class PQContentInfo(cms.ContentInfo):
        _fields = list(cms.ContentInfo._fields)
        _oid_specs = {**cms.ContentInfo._oid_specs, 'signed_data': PQSignedData}

    return PQContentInfo


def _path(value, field):
    if not isinstance(value, str) or not value.strip():
        raise Refusal(f'{field} must be an explicit absolute path.')
    value = value.strip()
    if any(ord(c) < 32 for c in value) or '*' in value or '?' in value:
        raise Refusal(f'{field} contains unsupported path characters.')
    p = Path(value)
    if not p.is_absolute() or value.startswith(('\\\\', '//')):
        raise Refusal(f'{field} must be a local absolute path.')
    if os.name == 'nt':
        import ctypes
        if ':' in value[2:] or ctypes.windll.kernel32.GetDriveTypeW(p.anchor) == 4:
            raise Refusal(f'{field} must be a local file, without alternate streams.')
        if re.fullmatch(r'(CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])', p.stem, re.I):
            raise Refusal(f'{field} is a reserved device name.')
    return p


def _limit(config, maximum=MAX_FILE):
    value = config.get('max_input_bytes', maximum)
    if type(value) is not int and not (
            isinstance(value, str) and re.fullmatch(r'[0-9]+', value.strip())):
        raise Refusal('max_input_bytes must be a positive integer.')
    try:
        value = int(value)
    except (ValueError, TypeError):
        raise Refusal('max_input_bytes must be a positive integer.') from None
    if not 1 <= value <= maximum:
        raise Refusal(f'max_input_bytes must be between 1 and {maximum}.')
    return value


def _read(value, field, limit):
    path = _path(value, field)
    if not path.is_file():
        raise Refusal(f'{field} does not name a regular file.')
    with path.open('rb') as stream:
        data = stream.read(limit + 1)
    if len(data) > limit:
        raise Refusal(f'{field} exceeds the configured size limit.')
    return data


def _write_new(value, data, field='output_path'):
    path = _path(str(value), field)
    path.parent.mkdir(parents=True, exist_ok=True)
    # Exclusive creation refuses existing files, links, and alias collisions.
    # Bytes are fully produced/authenticated in memory before exposing an output.
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, 'O_BINARY', 0), 0o600)
    try:
        with os.fdopen(fd, 'wb') as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
    except BaseException:
        path.unlink(missing_ok=True)  # This invocation exclusively created it.
        raise
    return str(path)


def _spki(public_key):
    _, _, serialization, _, _ = _deps()
    return public_key.public_bytes(serialization.Encoding.DER,
                                   serialization.PublicFormat.SubjectPublicKeyInfo)


def _key_id(public_key):
    return hashlib.sha256(_spki(public_key)).digest()


def _public(value, field='public_key_path'):
    _, _, serialization, mlkem, mldsa = _deps()
    data = _read(value, field, 65536)
    key = (serialization.load_pem_public_key(data) if data.startswith(b'-----BEGIN')
           else serialization.load_der_public_key(data))
    if not isinstance(key, (mlkem.MLKEM1024PublicKey, mldsa.MLDSA87PublicKey)):
        raise Refusal('Only ML-KEM-1024 and ML-DSA-87 public keys are accepted.')
    return key


def _protect(private_key):
    if os.name != 'nt':
        raise Refusal('Protected private keys require Windows DPAPI for the current account.')
    import win32crypt
    _, _, serialization, _, _ = _deps()
    raw = private_key.private_bytes(serialization.Encoding.DER,
                                   serialization.PrivateFormat.PKCS8,
                                   serialization.NoEncryption())
    return KEY_MAGIC + win32crypt.CryptProtectData(
        raw, 'Tlamatini PQC private key', KEY_ENTROPY, None, None, 1)


def _private(value, field='private_key_ref'):
    if os.name != 'nt':
        raise Refusal('Protected private keys require Windows DPAPI for the current account.')
    import win32crypt
    _, _, serialization, mlkem, mldsa = _deps()
    blob = _read(value, field, 65536)
    if not blob.startswith(KEY_MAGIC):
        raise Refusal('The key reference is not a protected Tlamatini PQC private key.')
    _, raw = win32crypt.CryptUnprotectData(blob[len(KEY_MAGIC):], KEY_ENTROPY, None, None, 1)
    key = serialization.load_der_private_key(raw, password=None)
    if not isinstance(key, (mlkem.MLKEM1024PrivateKey, mldsa.MLDSA87PrivateKey)):
        raise Refusal('The protected key has an unsupported algorithm.')
    return key


def _certificate(value, field='certificate_path'):
    x509, _, _, _, _ = _deps()
    data = _read(value, field, 131072)
    return (x509.load_pem_x509_certificate(data) if data.startswith(b'-----BEGIN')
            else x509.load_der_x509_certificate(data))


def _extension(cert, kind):
    try:
        return cert.extensions.get_extension_for_class(kind).value
    except _deps()[0].ExtensionNotFound:
        raise Refusal('The certificate is missing a required extension.') from None


def _cert_policy(cert, purpose):
    from asn1crypto import x509 as asn1x509
    x509, _, serialization, mlkem, mldsa = _deps()
    # Raw signature verification alone does not bind the two X.509 algorithm
    # identifiers. Require the profile on both the signed TBS and outer value.
    encoded = cert.public_bytes(serialization.Encoding.DER)
    parsed = asn1x509.Certificate.load(encoded, strict=True)
    _require_algorithm(parsed['signature_algorithm'], MLDSA)
    _require_algorithm(parsed['tbs_certificate']['signature'], MLDSA)
    now = datetime.now(timezone.utc)
    if not cert.not_valid_before_utc <= now <= cert.not_valid_after_utc:
        raise Refusal('The certificate is outside its validity period.')
    if any(ext.oid == x509.ExtensionOID.EXTENDED_KEY_USAGE for ext in cert.extensions):
        raise Refusal('Extended key usage is outside this application-certificate profile, whether critical or not.')
    allowed = {x509.ExtensionOID.BASIC_CONSTRAINTS, x509.ExtensionOID.KEY_USAGE,
               x509.ExtensionOID.SUBJECT_ALTERNATIVE_NAME,
               x509.ExtensionOID.SUBJECT_KEY_IDENTIFIER,
               x509.ExtensionOID.AUTHORITY_KEY_IDENTIFIER}
    if any(ext.critical and ext.oid not in allowed for ext in cert.extensions):
        raise Refusal('An unsupported critical certificate extension prevents validation.')
    constraints = _extension(cert, x509.BasicConstraints)
    usage = _extension(cert, x509.KeyUsage)
    public = cert.public_key()
    if purpose == 'ca':
        if not (constraints.ca and usage.key_cert_sign and
                isinstance(public, mldsa.MLDSA87PublicKey)):
            raise Refusal('The issuer must be an ML-DSA-87 CA authorized to sign certificates.')
    elif purpose == 'kem':
        if constraints.ca or not usage.key_encipherment or not isinstance(public, mlkem.MLKEM1024PublicKey):
            raise Refusal('The recipient must be an ML-KEM-1024 key-encipherment leaf certificate.')
    elif constraints.ca or not usage.digital_signature or not isinstance(public, mldsa.MLDSA87PublicKey):
        raise Refusal('The signer must be an ML-DSA-87 digital-signature leaf certificate.')
    return public


def _cert_key_id(cert):
    return _bounded_key_id(_extension(cert, _deps()[0].SubjectKeyIdentifier).digest)


def _bounded_key_id(value):
    if not isinstance(value, bytes) or not 1 <= len(value) <= 64:
        raise Refusal('A subject key identifier must contain between 1 and 64 bytes in this profile.')
    return value


def _trust(cert, anchor_path, purpose):
    _cert_policy(cert, purpose)
    if not anchor_path:
        return False, 'not_evaluated'
    anchor = _certificate(anchor_path, 'trusted_ca_path')
    issuer_key = _cert_policy(anchor, 'ca')
    if anchor.issuer != anchor.subject:
        raise Refusal('The explicit trust anchor must be a self-signed root CA.')
    if anchor.signature_algorithm_oid.dotted_string != MLDSA:
        raise Refusal('The trust anchor signature must use ML-DSA-87.')
    issuer_key.verify(anchor.signature, anchor.tbs_certificate_bytes)
    if cert.issuer != anchor.subject or cert.signature_algorithm_oid.dotted_string != MLDSA:
        raise Refusal('The certificate is not issued by the explicit ML-DSA-87 trust anchor.')
    if cert.not_valid_before_utc < anchor.not_valid_before_utc or cert.not_valid_after_utc > anchor.not_valid_after_utc:
        raise Refusal('The certificate validity exceeds its issuer validity.')
    aki = _extension(cert, _deps()[0].AuthorityKeyIdentifier).key_identifier
    if aki != _cert_key_id(anchor):
        raise Refusal('The certificate authority key identifier does not match the trust anchor.')
    issuer_key.verify(cert.signature, cert.tbs_certificate_bytes)
    return True, 'trusted_direct_root_no_revocation_check'


def _algorithm_id(cls, oid):
    # Explicit None suppresses asn1crypto's legacy NULL default for SHA-512.
    return cls({'algorithm': oid, 'parameters': None})


def _require_algorithm(value, oid):
    if value['algorithm'].dotted != oid or value['parameters'].contents:
        raise Refusal('An unsupported algorithm identifier or parameters were supplied.')
    # NULL has empty contents as well, but must still be rejected.
    if value['parameters'].dump():
        raise Refusal('Algorithm parameters must be absent for this profile.')


def _bound_cms_metadata(container, expected_content_type):
    """Bound the small control fields before recursively decoding any CMS tree.

    The bulk encrypted OCTET STRING may be large; recipient information,
    signatures and certificates cannot consume that same size allowance.
    Checking loaded .contents keeps unsupported nested values unexpanded.
    """
    from asn1crypto import core

    def absent(value):
        return isinstance(value, core.Void)

    content_type = container['content_type']
    if len(content_type.contents) > 32 or content_type.native != expected_content_type:
        raise Refusal('The CMS content type is outside the requested operation profile.')
    content = container['content']
    if len(content['version'].contents) > 4:
        raise Refusal('The CMS version field is oversized.')
    if expected_content_type == 'authenticated_enveloped_data':
        for field in ('originator_info', 'auth_attrs', 'unauth_attrs'):
            if not absent(content[field]):
                raise Refusal('This envelope contains attributes outside the supported profile.')
        recipients = content['recipient_infos']
        if len(recipients.contents) > 8192:
            raise Refusal('CMS recipient metadata exceeds the supported size limit.')
        if len(recipients) != 1:
            raise Refusal('This profile requires exactly one CMS recipient.')
        info = content['auth_encrypted_content_info']
        algorithm = info['content_encryption_algorithm']
        if (len(info['content_type'].contents) > 32 or
                len(algorithm['algorithm'].contents) > 32 or
                len(algorithm['parameters'].contents) > 128):
            raise Refusal('CMS content-algorithm metadata exceeds the supported size limit.')
        ciphertext = info['encrypted_content']
        if absent(ciphertext) or ciphertext.method != 0 or len(ciphertext.contents) > MAX_FILE:
            raise Refusal('Encrypted content must be a bounded primitive OCTET STRING.')
        if len(content['mac'].contents) != 16:
            raise Refusal('This profile requires a 128-bit authentication tag.')
    elif expected_content_type == 'signed_data':
        if not absent(content['crls']):
            raise Refusal('Embedded revocation information is outside this profile.')
        if len(content['certificates'].contents) > 32768:
            raise Refusal('CMS certificate metadata exceeds the supported size limit.')
        if len(content['signer_infos'].contents) > 16384:
            raise Refusal('CMS signer metadata exceeds the supported size limit.')
        if len(content['digest_algorithms'].contents) > 512:
            raise Refusal('CMS digest metadata exceeds the supported size limit.')
        if len(content['signer_infos']) != 1 or len(content['digest_algorithms']) != 1:
            raise Refusal('This profile requires exactly one signer and digest algorithm.')
        encapsulated = content['encap_content_info']
        if len(encapsulated['content_type'].contents) > 32:
            raise Refusal('CMS signed-content metadata exceeds the supported size limit.')
        if not absent(encapsulated['content']):
            raise Refusal('The signature must be detached.')
        signer = content['signer_infos'][0]
        if not absent(signer['unsigned_attrs']):
            raise Refusal('Unsigned attributes are outside this signature profile.')
        if len(signer['signed_attrs'].contents) > 2048:
            raise Refusal('CMS signed-attribute metadata exceeds the supported size limit.')


def _parse_der(data, cls, expected_content_type=None):
    try:
        value = cls.load(data, strict=True)
        if expected_content_type is not None:
            _bound_cms_metadata(value, expected_content_type)
        if value.dump(force=True) != data:
            raise Refusal('Noncanonical DER is not accepted.')
        return value
    except Refusal:
        raise
    except (ValueError, TypeError, KeyError, IndexError):
        raise Refusal('The input is not a supported canonical DER container.') from None


def _kek(secret, wrap, length=32, ukm=None):
    from cryptography.hazmat.primitives.kdf.hkdf import HKDF
    _, hashes, _, _, _ = _deps()
    _, _, _, OtherInfo, _ = _cms_types()
    values = {'wrap': wrap, 'kek_length': length}
    if ukm is not None:
        values['ukm'] = ukm
    return HKDF(algorithm=hashes.SHA256(), length=length, salt=None,
                info=OtherInfo(values).dump()).derive(secret)


def _keygen(config, result):
    _, _, serialization, mlkem, mldsa = _deps()
    algorithm = config.get('key_type', 'ML-KEM-1024')
    factories = {'ML-KEM-1024': mlkem.MLKEM1024PrivateKey,
                 'ML-DSA-87': mldsa.MLDSA87PrivateKey}
    if algorithm not in factories:
        raise Refusal('key_type must be ML-KEM-1024 or ML-DSA-87.')
    directory = _path(config.get('output_dir'), 'output_dir')
    label = config.get('key_label', 'key')
    if not isinstance(label, str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{0,63}', label):
        raise Refusal('key_label must contain 1–64 ASCII letters, digits, underscores or hyphens.')
    public_path = directory / (label + '.public.pem')
    private_path = directory / (label + '.private.p8.dpapi')
    if public_path.exists() or private_path.exists():
        raise Refusal('A key output already exists; choose a new key_label.')
    private = factories[algorithm].generate()
    public = private.public_key()
    protected = _protect(private)
    pem = public.public_bytes(serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo)
    # Write private first. If public creation fails, remove ONLY our private output.
    saved_private = _write_new(private_path, protected, 'private_key_ref')
    try:
        saved_public = _write_new(public_path, pem, 'public_key_path')
    except BaseException:
        Path(saved_private).unlink(missing_ok=True)
        raise
    result.update(status='created', success=True, algorithm=algorithm,
                  public_key_path=saved_public, private_key_ref=saved_private,
                  key_id=_key_id(public).hex(), message='Key pair created; private key protected by Windows DPAPI.')


def _encrypt(config, result):
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    from cryptography.hazmat.primitives.keywrap import aes_key_wrap
    _, _, _, mlkem, _ = _deps()
    cms, algos, KEMRecipientInfo, _, GCMParameters = _cms_types()
    certificate_path = config.get('recipient_certificate_path', '')
    public_path = config.get('recipient_public_key_path', '')
    if bool(certificate_path) == bool(public_path):
        raise Refusal('Supply exactly one recipient certificate or recipient public key.')
    if certificate_path:
        cert = _certificate(certificate_path, 'recipient_certificate_path')
        public = _cert_policy(cert, 'kem')
        trusted, trust_status = _trust(cert, config.get('trusted_ca_path', ''), 'kem')
        kid = _cert_key_id(cert)
    else:
        if config.get('trusted_ca_path'):
            raise Refusal('Certificate trust requires recipient_certificate_path.')
        public = _public(public_path, 'recipient_public_key_path')
        trusted, trust_status = False, 'public_key_supplied_no_identity_validation'
        kid = _key_id(public)
    if not isinstance(public, mlkem.MLKEM1024PublicKey):
        raise Refusal('Encryption requires an ML-KEM-1024 recipient key.')
    data = _read(config.get('input_path'), 'input_path', _limit(config))
    secret, kemct = public.encapsulate()
    cek, nonce = os.urandom(32), os.urandom(12)
    wrap = _algorithm_id(cms.KeyEncryptionAlgorithm, AES256KW)
    encrypted_key = aes_key_wrap(_kek(secret, wrap), cek)
    encrypted = AESGCM(cek).encrypt(nonce, data, None)
    kri = KEMRecipientInfo({
        'version': 'v0', 'rid': cms.RecipientIdentifier(name='subject_key_identifier', value=kid),
        'kem': _algorithm_id(algos.AlgorithmIdentifier, MLKEM), 'kemct': kemct,
        'kdf': _algorithm_id(algos.AlgorithmIdentifier, HKDF256), 'kek_length': 32,
        'wrap': wrap, 'encrypted_key': encrypted_key,
    })
    envelope = cms.AuthEnvelopedData({
        'version': 'v0',
        'recipient_infos': [cms.RecipientInfo(name='ori', value={
            'ori_type': KEM_ORI, 'ori_value': kri})],
        'auth_encrypted_content_info': {
            'content_type': 'data',
            'content_encryption_algorithm': {'algorithm': AES256GCM,
                'parameters': GCMParameters({'nonce': nonce, 'icvlen': 16})},
            'encrypted_content': encrypted[:-16],
        },
        'mac': encrypted[-16:],
    })
    encoded = cms.ContentInfo({'content_type': 'authenticated_enveloped_data',
                               'content': envelope}).dump()
    output = _write_new(config.get('output_path'), encoded)
    result.update(status='created', success=True, algorithm='ML-KEM-1024/HKDF-SHA256/AES-256-KW/AES-256-GCM',
                  output_path=output, recipient_key_id=kid.hex(), trusted=trusted,
                  trust_status=trust_status, bytes_processed=len(data),
                  sha256=hashlib.sha256(encoded).hexdigest(), message='Authenticated CMS envelope created.')


def _decrypt(config, result):
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    from cryptography.hazmat.primitives.keywrap import aes_key_unwrap
    _, _, _, mlkem, _ = _deps()
    cms, _, KEMRecipientInfo, _, GCMParameters = _cms_types()
    private = _private(config.get('private_key_ref'))
    if not isinstance(private, mlkem.MLKEM1024PrivateKey):
        raise Refusal('Decryption requires an ML-KEM-1024 private key.')
    encoded = _read(config.get('input_path'), 'input_path', _limit(config, MAX_CONTAINER))
    container = _parse_der(encoded, cms.ContentInfo, 'authenticated_enveloped_data')
    if container['content_type'].native != 'authenticated_enveloped_data':
        raise Refusal('Expected a CMS AuthEnvelopedData container.')
    envelope = container['content']
    if envelope['version'].native != 'v0' or len(envelope['recipient_infos']) != 1:
        raise Refusal('This profile requires version 0 and exactly one recipient.')
    for field in ('originator_info', 'auth_attrs', 'unauth_attrs'):
        if envelope[field].native is not None:
            raise Refusal('This envelope contains attributes outside the supported profile.')
    recipient = envelope['recipient_infos'][0]
    if recipient.name != 'ori' or recipient.chosen['ori_type'].dotted != KEM_ORI:
        raise Refusal('Expected an RFC 9629 KEM recipient.')
    kri = _parse_der(recipient.chosen['ori_value'].dump(), KEMRecipientInfo)
    if kri['version'].native != 'v0' or kri['rid'].name != 'subject_key_identifier':
        raise Refusal('Unsupported KEM recipient version or identifier.')
    _bounded_key_id(kri['rid'].native)
    _require_algorithm(kri['kem'], MLKEM)
    _require_algorithm(kri['kdf'], HKDF256)
    _require_algorithm(kri['wrap'], AES256KW)
    if kri['kek_length'].native != 32 or len(kri['kemct'].native) != 1568:
        raise Refusal('Incorrect ML-KEM-1024 encapsulation or KEK length.')
    if len(kri['encrypted_key'].native) != 40:
        raise Refusal('Incorrect wrapped content-key length.')
    # The recipient identifier can come from a certificate SKI (not necessarily
    # SHA-256 SPKI). Authentication of the actual recipient is key unwrap + GCM.
    content = envelope['auth_encrypted_content_info']
    if content['content_type'].dotted != DATA or content['content_encryption_algorithm']['algorithm'].dotted != AES256GCM:
        raise Refusal('Unsupported CMS content type or content-encryption algorithm.')
    gcm = _parse_der(content['content_encryption_algorithm']['parameters'].dump(), GCMParameters)
    nonce, tag = gcm['nonce'].native, envelope['mac'].native
    if len(nonce) != 12 or gcm['icvlen'].native != 16 or len(tag) != 16:
        raise Refusal('This profile requires a 96-bit nonce and a 128-bit authentication tag.')
    ciphertext = content['encrypted_content'].native
    if ciphertext is None or len(ciphertext) > MAX_FILE:
        raise Refusal('Missing or oversized encrypted content.')
    secret = private.decapsulate(kri['kemct'].native)
    ukm = kri['ukm'].native
    if ukm is not None and len(ukm) > 1024:
        raise Refusal('KEM user keying material is too large.')
    cek = aes_key_unwrap(_kek(secret, kri['wrap'], ukm=ukm), kri['encrypted_key'].native)
    cleartext = AESGCM(cek).decrypt(nonce, ciphertext + tag, None)
    output = _write_new(config.get('output_path'), cleartext)
    result.update(status='created', success=True, algorithm='ML-KEM-1024/HKDF-SHA256/AES-256-KW/AES-256-GCM',
                  output_path=output, bytes_processed=len(cleartext),
                  recipient_key_id=_key_id(private.public_key()).hex(),
                  sha256=hashlib.sha256(cleartext).hexdigest(),
                  message='CMS content authenticated and decrypted; sender identity is not established by encryption.')


def _sign(config, result):
    _, _, serialization, _, mldsa = _deps()
    from asn1crypto import x509 as asn1x509
    cms, algos, _, _, _ = _cms_types()
    private = _private(config.get('private_key_ref'))
    if not isinstance(private, mldsa.MLDSA87PrivateKey):
        raise Refusal('Signing requires an ML-DSA-87 private key, never an ML-KEM key.')
    data = _read(config.get('input_path'), 'input_path', _limit(config))
    kid = _key_id(private.public_key())
    certificates = None
    cert_path = config.get('signer_certificate_path', '')
    if cert_path:
        cert = _certificate(cert_path, 'signer_certificate_path')
        public = _cert_policy(cert, 'sign')
        if _spki(public) != _spki(private.public_key()):
            raise Refusal('The signing key does not match the signer certificate.')
        kid = _cert_key_id(cert)
        certificates = [asn1x509.Certificate.load(cert.public_bytes(serialization.Encoding.DER))]
    attrs = cms.CMSAttributes([
        {'type': 'content_type', 'values': ['data']},
        {'type': 'message_digest', 'values': [hashlib.sha512(data).digest()]},
    ])
    signature = private.sign(attrs.dump())
    digest = _algorithm_id(algos.DigestAlgorithm, SHA512)
    signed = cms.SignedData({
        'version': 'v3', 'digest_algorithms': [digest],
        'encap_content_info': {'content_type': 'data'},
        'signer_infos': [{
            'version': 'v3', 'sid': cms.SignerIdentifier(name='subject_key_identifier', value=kid),
            'digest_algorithm': digest, 'signed_attrs': attrs,
            'signature_algorithm': _algorithm_id(algos.SignedDigestAlgorithm, MLDSA),
            'signature': signature,
        }],
    })
    if certificates is not None:
        signed['certificates'] = certificates
    encoded = cms.ContentInfo({'content_type': 'signed_data', 'content': signed}).dump()
    output = _write_new(config.get('output_path'), encoded)
    result.update(status='created', success=True, algorithm='ML-DSA-87/SHA-512/CMS',
                  output_path=output, key_id=kid.hex(), bytes_processed=len(data),
                  sha256=hashlib.sha256(encoded).hexdigest(), message='Detached CMS signature created.')


def _verify(config, result):
    x509, _, _, _, mldsa = _deps()
    data = _read(config.get('input_path'), 'input_path', _limit(config))
    encoded = _read(config.get('signature_path'), 'signature_path', 1024 * 1024)
    container = _parse_der(encoded, _signed_content_info_type(), 'signed_data')
    if container['content_type'].native != 'signed_data':
        raise Refusal('Expected a detached CMS SignedData signature.')
    signed = container['content']
    if signed['version'].native != 'v3' or len(signed['signer_infos']) != 1 or len(signed['digest_algorithms']) != 1:
        raise Refusal('This profile requires version 3 and exactly one signer and digest algorithm.')
    _require_algorithm(signed['digest_algorithms'][0], SHA512)
    if signed['encap_content_info']['content_type'].dotted != DATA or signed['encap_content_info']['content'].native is not None:
        raise Refusal('The signature must be detached and identify data content.')
    if signed['crls'].native is not None:
        raise Refusal('Embedded revocation information is outside this profile.')
    signer = signed['signer_infos'][0]
    if signer['version'].native != 'v3' or signer['sid'].name != 'subject_key_identifier':
        raise Refusal('Unsupported signer version or identifier.')
    _require_algorithm(signer['digest_algorithm'], SHA512)
    _require_algorithm(signer['signature_algorithm'], MLDSA)
    if signer['unsigned_attrs'].native is not None:
        raise Refusal('Unsigned attributes are outside this signature profile.')
    attrs = signer['signed_attrs']
    if len(attrs) != 2:
        raise Refusal('Exactly the content-type and message-digest signed attributes are required.')
    values = {}
    for attr in attrs:
        kind = attr['type'].native
        if kind in values or kind not in ('content_type', 'message_digest') or len(attr['values']) != 1:
            raise Refusal('Duplicate, missing or unsupported signed attributes.')
        values[kind] = attr['values'][0].native
    if values.get('content_type') != 'data' or not hmac.compare_digest(
            values.get('message_digest', b''), hashlib.sha512(data).digest()):
        raise Refusal('The content digest or content type does not match the signature.')
    kid = _bounded_key_id(signer['sid'].native)
    cert = None
    certs = signed['certificates']
    if certs.contents:
        if len(certs) != 1 or certs[0].name != 'certificate':
            raise Refusal('This profile accepts at most one embedded signer certificate.')
        cert = x509.load_der_x509_certificate(certs[0].chosen.dump())
        public = _cert_policy(cert, 'sign')
        if _cert_key_id(cert) != kid:
            raise Refusal('The signer identifier does not match its certificate.')
    else:
        public = _public(config.get('public_key_path'))
        if _key_id(public) != kid:
            raise Refusal('The signer identifier does not match the supplied public key.')
    if config.get('public_key_path'):
        pinned = _public(config['public_key_path'])
        if _spki(pinned) != _spki(public):
            raise Refusal('The embedded signer does not match the supplied public key.')
    if not isinstance(public, mldsa.MLDSA87PublicKey) or len(signer['signature'].native) != 4627:
        raise Refusal('An ML-DSA-87 public key and signature are required.')
    public.verify(signer['signature'].native, attrs.untag().dump())
    result.update(signature_valid=True, key_id=kid.hex(), bytes_processed=len(data),
                  algorithm='ML-DSA-87/SHA-512/CMS', sha256=hashlib.sha256(data).hexdigest())
    if config.get('trusted_ca_path') and cert is None:
        raise Refusal('Certificate trust cannot be established without a signer certificate.')
    trusted, trust_status = (_trust(cert, config.get('trusted_ca_path', ''), 'sign')
                             if cert else (False, 'public_key_supplied_no_identity_validation'))
    result.update(status='valid', success=True, trusted=trusted, trust_status=trust_status,
                  message='Signature valid. Certificate trust is reported separately; no revocation service was queried.')


def _subject(config):
    x509, _, _, _, _ = _deps()
    attrs = []
    for field, oid, maximum in (
            ('common_name', x509.NameOID.COMMON_NAME, 64),
            ('organization', x509.NameOID.ORGANIZATION_NAME, 64),
            ('country', x509.NameOID.COUNTRY_NAME, 2)):
        value = config.get(field, '')
        if not isinstance(value, str) or len(value) > maximum or any(ord(c) < 32 for c in value):
            raise Refusal(f'{field} has invalid characters or length.')
        if field == 'common_name' and not value.strip():
            raise Refusal('common_name is required.')
        if value:
            if field == 'country' and not re.fullmatch('[A-Z]{2}', value):
                raise Refusal('country must be a two-letter uppercase country code.')
            attrs.append(x509.NameAttribute(oid, value))
    return x509.Name(attrs)


def _certify(config, result):
    x509, _, serialization, mlkem, mldsa = _deps()
    private = _private(config.get('issuer_private_key_ref'), 'issuer_private_key_ref')
    if not isinstance(private, mldsa.MLDSA87PrivateKey):
        raise Refusal('Certificates must be signed with an ML-DSA-87 issuer key.')
    action = config.get('action', 'issue')
    if action not in ('self_signed_ca', 'issue'):
        raise Refusal('action must be self_signed_ca or issue.')
    days = config.get('validity_days', 365)
    if isinstance(days, bool) or not str(days).isdigit() or not 1 <= int(days) <= 3650:
        raise Refusal('validity_days must be an integer between 1 and 3650.')
    now = datetime.now(timezone.utc).replace(microsecond=0)
    start, end = now - timedelta(minutes=1), now + timedelta(days=int(days))
    subject = _subject(config)
    is_ca = action == 'self_signed_ca'
    if is_ca:
        if config.get('issuer_certificate_path') or config.get('subject_public_key_path'):
            raise Refusal('A self-signed CA uses its issuer private key; omit other certificate/key paths.')
        public, issuer = private.public_key(), subject
        issuer_kid = _key_id(public)
    else:
        public = _public(config.get('subject_public_key_path'), 'subject_public_key_path')
        issuer_cert = _certificate(config.get('issuer_certificate_path'), 'issuer_certificate_path')
        issuer_public = _cert_policy(issuer_cert, 'ca')
        if _spki(issuer_public) != _spki(private.public_key()):
            raise Refusal('The issuer private key does not match its CA certificate.')
        if issuer_cert.issuer != issuer_cert.subject or issuer_cert.signature_algorithm_oid.dotted_string != MLDSA:
            raise Refusal('This issuance profile requires a self-signed ML-DSA-87 root CA.')
        issuer_public.verify(issuer_cert.signature, issuer_cert.tbs_certificate_bytes)
        if end > issuer_cert.not_valid_after_utc:
            raise Refusal('Requested validity exceeds the issuer certificate validity.')
        start = max(start, issuer_cert.not_valid_before_utc)
        issuer, issuer_kid = issuer_cert.subject, _cert_key_id(issuer_cert)
    kem = isinstance(public, mlkem.MLKEM1024PublicKey)
    if not kem and not isinstance(public, mldsa.MLDSA87PublicKey):
        raise Refusal('Only ML-KEM-1024 and ML-DSA-87 subject keys are supported.')
    builder = (x509.CertificateBuilder().subject_name(subject).issuer_name(issuer)
               .public_key(public).serial_number(x509.random_serial_number())
               .not_valid_before(start).not_valid_after(end)
               .add_extension(x509.BasicConstraints(ca=is_ca, path_length=0 if is_ca else None), critical=True)
               .add_extension(x509.KeyUsage(
                   digital_signature=not kem and not is_ca, content_commitment=False,
                   key_encipherment=kem, data_encipherment=False, key_agreement=False,
                   key_cert_sign=is_ca, crl_sign=is_ca, encipher_only=False, decipher_only=False), critical=True)
               .add_extension(x509.SubjectKeyIdentifier(_key_id(public)), critical=False)
               .add_extension(x509.AuthorityKeyIdentifier(issuer_kid, None, None), critical=False))
    sans = []
    for field, cls in (('dns_names', x509.DNSName), ('email_addresses', x509.RFC822Name)):
        values = config.get(field, [])
        if not isinstance(values, list) or len(values) > 32:
            raise Refusal(f'{field} must be a list containing at most 32 names.')
        for value in values:
            if not isinstance(value, str) or not 1 <= len(value) <= 253 or any(ord(c) < 33 or ord(c) > 126 for c in value):
                raise Refusal(f'{field} must contain nonempty ASCII names.')
            sans.append(cls(value))
    if sans:
        builder = builder.add_extension(x509.SubjectAlternativeName(sans), critical=False)
    cert = builder.sign(private, algorithm=None)
    private.public_key().verify(cert.signature, cert.tbs_certificate_bytes)
    encoded = cert.public_bytes(serialization.Encoding.PEM)
    output = _write_new(config.get('output_path'), encoded)
    result.update(status='created', success=True, algorithm='ML-DSA-87/X.509',
                  output_path=output, certificate_path=output, key_id=_key_id(public).hex(),
                  certificate_serial=str(cert.serial_number), sha256=hashlib.sha256(encoded).hexdigest(),
                  message='X.509 certificate created. No system trust store was changed.')


def execute(operation, config):
    """Perform one typed operation; never include secrets or arbitrary exceptions."""
    result = dict.fromkeys(OUTPUT_FIELDS, '')
    result.update(status='error', success=False, operation=str(operation),
                  signature_valid=False, trusted=False, trust_status='not_evaluated', bytes_processed=0)
    try:
        if not isinstance(config, dict):
            raise Refusal('Configuration must be a mapping.')
        handler = {'keygen': _keygen, 'encrypt': _encrypt, 'decrypt': _decrypt,
                   'sign': _sign, 'verify': _verify, 'certify': _certify}.get(operation)
        if handler is None:
            raise Refusal('Unsupported post-quantum operation.')
        handler(config, result)
    except Refusal as exc:
        result.update(status='invalid' if operation == 'verify' else 'refused',
                      success=False, message=str(exc))
    except FileExistsError:
        result.update(status='refused', success=False, message='Output already exists; existing files are never overwritten.')
    except ImportError:
        result.update(status='error', success=False,
                      message='The carried Python requires cryptography 50.0.1, asn1crypto 1.5.1 and pywin32.')
    except OSError:
        result.update(status='error', success=False,
                      message='The local file could not be accessed or the protected key could not be unlocked by this Windows account.')
    except Exception:
        # Backend errors can contain supplied DER or key values. Never log them.
        result.update(status='invalid' if operation == 'verify' else 'refused', success=False,
                      message='Cryptographic validation failed: check the format, key, algorithm and authentication data.')
    return result

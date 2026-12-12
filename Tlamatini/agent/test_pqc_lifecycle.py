# Tlamatini — Created by Angela López Mendoza · @angelahack1
# Tlamatini Author Banner — do not remove
"""Persistent real copied-pool tests; run from a visible development console.

No Django imports, fake cryptography, live account, or user-profile scratch.
The child is the real product agent and inherits this visible test console.
"""
import importlib.util
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import unittest

import yaml

AGENT_ROOT = Path(__file__).parent / 'agents'
REPO = Path(__file__).resolve().parents[2]
NAMES = ('kyberkeygen', 'kyberencryptor', 'kyberdecryptor',
         'kybersigner', 'kyberverifsign', 'kybercertissuer')


@unittest.skipUnless(os.name == 'nt', 'The persisted private-key profile requires Windows DPAPI')
class PQCPoolLifecycleTests(unittest.TestCase):
    def setUp(self):
        scratch = REPO / 'Temp' / 'pqc-lifecycle-tests'
        scratch.mkdir(parents=True, exist_ok=True)
        self.temp = tempfile.TemporaryDirectory(dir=scratch)
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.pool = self.root / 'pools' / 'isolated_test'
        self.pool.mkdir(parents=True)
        self.output = self.root / 'outputs'
        self.output.mkdir()
        self.data = self.output / 'message.bin'
        self.data.write_bytes(b'PQC lifecycle payload\x00\xff\n')
        for name in NAMES:
            shutil.copytree(AGENT_ROOT / name, self.pool / (name + '_1'),
                            ignore=shutil.ignore_patterns('__pycache__', '*.log', 'agent.pid'))
        path = self.pool / 'kyberkeygen_1' / 'pqc_backend.py'
        spec = importlib.util.spec_from_file_location('pqc_lifecycle_backend', path)
        self.backend = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.backend)

    def run_pool(self, name, config, *, reanimated=False):
        directory = self.pool / (name + '_1')
        config = {'source_agents': [], 'target_agents': [], **config}
        (directory / 'config.yaml').write_text(yaml.safe_dump(config), encoding='utf-8')
        env = os.environ.copy()
        env.pop('PYTHONPATH', None)
        env.pop('AGENT_REANIMATED', None)
        env.update(PYTHONUTF8='1', PYTHONIOENCODING='utf-8',
                   TLAMATINI_TEMP=str(self.root), TEMP=str(self.root), TMP=str(self.root))
        if reanimated:
            env['AGENT_REANIMATED'] = '1'
        completed = subprocess.run([sys.executable, str(directory / (name + '.py'))],
                                   cwd=directory, env=env, capture_output=True,
                                   text=True, encoding='utf-8', timeout=30)
        self.assertFalse((directory / 'agent.pid').exists(), completed.stderr)
        log = (directory / (name + '_1.log')).read_text(encoding='utf-8')
        self.assertNotIn('Traceback', completed.stderr)
        token = 'INI_SECTION_' + name.upper() + '<<<\n'
        section = log.rsplit(token, 1)[1].split('\n>>>END_SECTION_', 1)[0]
        fields = dict(line.split(': ', 1) if ': ' in line else (line.rstrip(':'), '')
                      for line in section.splitlines())
        self.assertEqual(tuple(fields), self.backend.OUTPUT_FIELDS)
        self.assertNotIn('PRIVATE KEY-----', log)
        self.assertNotIn('PQC lifecycle payload', log)
        print(name + ': ' + fields['status'] + ' / ' + fields['message'], flush=True)
        return completed, fields, log

    def key(self, algorithm, label):
        result = self.backend.execute('keygen', {'key_type': algorithm,
            'output_dir': str(self.output), 'key_label': label})
        self.assertTrue(result['success'], result)
        return result

    def test_all_six_real_pool_agents_complete_and_reopen_artifacts(self):
        process, kem, _ = self.run_pool('kyberkeygen', {
            'key_type': 'ML-KEM-1024', 'output_dir': str(self.output), 'key_label': 'receiver'})
        self.assertEqual(process.returncode, 0)
        self.assertEqual(kem['success'], 'true')
        envelope = self.output / 'data.cms'
        process, encrypted, _ = self.run_pool('kyberencryptor', {
            'input_path': str(self.data), 'recipient_public_key_path': kem['public_key_path'],
            'output_path': str(envelope)})
        self.assertEqual(process.returncode, 0)
        self.assertEqual(encrypted['success'], 'true')
        plaintext = self.output / 'restored.bin'
        process, decrypted, _ = self.run_pool('kyberdecryptor', {
            'input_path': str(envelope), 'private_key_ref': kem['private_key_ref'],
            'output_path': str(plaintext)})
        self.assertEqual(process.returncode, 0)
        self.assertEqual(decrypted['success'], 'true')
        self.assertEqual(plaintext.read_bytes(), self.data.read_bytes())
        signer = self.key('ML-DSA-87', 'signer')
        signature = self.output / 'signature.p7s'
        process, signed, _ = self.run_pool('kybersigner', {
            'input_path': str(self.data), 'private_key_ref': signer['private_key_ref'],
            'output_path': str(signature)})
        self.assertEqual(process.returncode, 0)
        self.assertEqual(signed['success'], 'true')
        process, verified, _ = self.run_pool('kyberverifsign', {
            'input_path': str(self.data), 'signature_path': str(signature),
            'public_key_path': signer['public_key_path']})
        self.assertEqual(process.returncode, 0)
        self.assertEqual(verified['signature_valid'], 'true')
        self.assertEqual(verified['trusted'], 'false')
        certificate = self.output / 'root.pem'
        process, issued, _ = self.run_pool('kybercertissuer', {
            'action': 'self_signed_ca', 'issuer_private_key_ref': signer['private_key_ref'],
            'common_name': 'Isolated lifecycle test CA', 'output_path': str(certificate)})
        self.assertEqual(process.returncode, 0)
        self.assertEqual(issued['success'], 'true')
        from cryptography import x509
        cert = x509.load_pem_x509_certificate(certificate.read_bytes())
        cert.public_key().verify(cert.signature, cert.tbs_certificate_bytes)

    def test_failure_still_starts_downstream_and_removes_pid(self):
        target = self.pool / 'sentinel_1'
        target.mkdir()
        marker = target / 'arrived.txt'
        (target / 'sentinel.py').write_text(
            "from pathlib import Path\nPath(__file__).with_name('arrived.txt').write_text('ran')\n",
            encoding='utf-8')
        process, fields, _ = self.run_pool('kyberdecryptor', {
            'input_path': str(self.data), 'private_key_ref': str(self.output / 'missing.dpapi'),
            'output_path': str(self.output / 'should-not-exist'), 'target_agents': ['sentinel_1']})
        self.assertNotEqual(process.returncode, 0)
        self.assertEqual(fields['success'], 'false')
        deadline = time.monotonic() + 5
        while not marker.exists() and time.monotonic() < deadline:
            time.sleep(.05)
        self.assertTrue(marker.exists(), 'Failure must remain routable to a downstream Forker.')

    def test_reanimation_appends_logs_and_never_overwrites_completed_outputs(self):
        config = {'key_type': 'ML-KEM-1024', 'output_dir': str(self.output), 'key_label': 'persistent'}
        _, first, first_log = self.run_pool('kyberkeygen', config)
        public = Path(first['public_key_path']).read_bytes()
        private = Path(first['private_key_ref']).read_bytes()
        _, resumed, resumed_log = self.run_pool('kyberkeygen', config, reanimated=True)
        self.assertTrue(resumed_log.startswith(first_log))
        self.assertIn('REANIMATED', resumed_log)
        self.assertEqual(resumed['status'], 'refused')
        self.assertEqual(Path(first['public_key_path']).read_bytes(), public)
        self.assertEqual(Path(first['private_key_ref']).read_bytes(), private)
        config['key_label'] = 'fresh'
        _, _, fresh_log = self.run_pool('kyberkeygen', config)
        self.assertNotIn('REANIMATED', fresh_log)

    def test_invalid_signature_is_a_completed_read_only_diagnostic(self):
        invalid = self.output / 'bad.p7s'
        invalid.write_bytes(b'not a signature')
        process, fields, _ = self.run_pool('kyberverifsign', {
            'input_path': str(self.data), 'signature_path': str(invalid)})
        self.assertEqual(process.returncode, 0)
        self.assertEqual(fields['status'], 'invalid')
        self.assertEqual(fields['signature_valid'], 'false')

    def test_bad_target_cannot_escape_the_pool_or_run_before_validation(self):
        process, fields, _ = self.run_pool('kyberkeygen', {
            'output_dir': str(self.output), 'key_label': 'not-created',
            'target_agents': ['../outside_1']})
        self.assertNotEqual(process.returncode, 0)
        self.assertEqual(fields['success'], 'false')
        self.assertFalse((self.output / 'not-created.public.pem').exists())


if __name__ == '__main__':
    unittest.main(verbosity=2)

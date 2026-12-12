/* Tlamatini Author Banner — Created by Angela López Mendoza · @angelahack1 */
// Run node --test Tests/test_pqc_frontend.cjs in a verified visible console.
// Execute shipped mapper, tooltip and connector functions; no network or DOM.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { test } = require('node:test');
const vm = require('node:vm');

const jsRoot = path.join(__dirname, '../Tlamatini/agent/static/agent/js');
const names = ['KyberKeyGen', 'KyberEncryptor', 'KyberDecryptor',
    'KyberSigner', 'KyberVerifSign', 'KyberCertIssuer'];

function shipped(filename, name) {
    const source = fs.readFileSync(path.join(jsRoot, filename), 'utf8').replaceAll('\r\n', '\n');
    const match = new RegExp('^(?:async )?function ' + name + '\\(', 'm').exec(source);
    assert.ok(match, name + ' must exist in shipped ' + filename);
    const end = source.indexOf('\n}', match.index);
    assert.ok(end > match.index, name + ' must close at the top level');
    return source.slice(match.index, end + 2);
}

function mapper() {
    const sandbox = {};
    for (const name of ['_parseKeyValuePairs', '_mapToolArgsToAgentConfig', '_poolBase']) {
        vm.runInNewContext(shipped('agent_page_chat.js', name), sandbox);
    }
    return (name, args) => JSON.parse(JSON.stringify(
        sandbox._mapToolArgsToAgentConfig(name, args, 'chat_agent_' + name.toLowerCase())));
}

test('Six PQC branches preserve all typed fields and ignore unknown raw material', () => {
    const map = mapper();
    const common = { input_path: 'C:/PQC/input.dat', output_path: 'C:/PQC/new.cms', max_input_bytes: 1024 };
    const configs = [
        { key_type: 'ML-DSA-87', output_dir: 'C:/PQC/keys', key_label: 'issuer' },
        { ...common, recipient_public_key_path: 'C:/PQC/recipient.pem',
            recipient_certificate_path: 'C:/PQC/recipient.crt', trusted_ca_path: 'C:/PQC/ca.pem' },
        { ...common, private_key_ref: 'C:\\PQC\\Private keys\\recipient.private.p8.dpapi' },
        { ...common, private_key_ref: 'C:/PQC/signer.private.p8.dpapi', signer_certificate_path: 'C:/PQC/signer.pem' },
        { input_path: common.input_path, signature_path: 'C:/PQC/message.p7s',
            public_key_path: 'C:/PQC/signer.public.pem', trusted_ca_path: 'C:/PQC/ca.pem', max_input_bytes: 1024 },
        { action: 'issue', subject_public_key_path: 'C:/PQC/subject.pem',
            issuer_private_key_ref: 'C:/PQC/ca.private.p8.dpapi', issuer_certificate_path: 'C:/PQC/ca.crt',
            common_name: 'Example Local', organization: 'Example', country: 'MX', validity_days: 30,
            dns_names: ['example.test', 'second.example.test'], email_addresses: ['user@example.test'],
            output_path: 'C:/PQC/new.crt' },
    ];
    names.forEach((name, index) => {
        assert.deepEqual(map(name, { ...configs[index], private_key_bytes: 'MUST_NOT_EXPORT',
            plaintext: 'MUST_NOT_EXPORT', arbitrary_command: 'MUST_NOT_EXPORT' }), configs[index], name);
    });
});

test('Request-string file and protected-key references survive Create Flow', () => {
    const map = mapper();
    const input = 'C:\\PQC\\Message input.bin';
    const reference = 'C:\\PQC\\Signer keys\\signer.private.p8.dpapi';
    const output = 'C:\\PQC\\Signatures\\message.p7s';
    const config = map('KyberSigner', {
        request: "input_path='" + input + "', private_key_ref='" + reference +
            "', output_path='" + output + "', max_input_bytes=4096",
    });
    assert.deepEqual(config, { input_path: input, private_key_ref: reference,
        output_path: output, max_input_bytes: 4096 });
    const roundTrip = JSON.parse(JSON.stringify({ nodes: [{ text: 'KyberSigner', configData: config }] }));
    assert.equal(roundTrip.nodes[0].configData.private_key_ref, reference);
});

test('Certificate JSON lists and integer limits retain their native types', () => {
    const map = mapper();
    assert.deepEqual(map('KyberCertIssuer', {
        request: 'action=issue, validity_days=30, dns_names=["example.test","two.example.test"], email_addresses=["one@example.test"]',
    }), { action: 'issue', validity_days: 30, dns_names: ['example.test', 'two.example.test'],
        email_addresses: ['one@example.test'] });
    for (const name of ['KyberEncryptor', 'KyberDecryptor', 'KyberSigner', 'KyberVerifSign']) {
        assert.deepEqual(map(name, { max_input_bytes: '2048' }), { max_input_bytes: 2048 });
        assert.deepEqual(map(name, { max_input_bytes: 'invalid' }), { max_input_bytes: 'invalid' });
    }
    assert.deepEqual(map('KyberCertIssuer', { dns_names: 'not-json', validity_days: 'invalid' }),
        { dns_names: 'not-json', validity_days: 'invalid' });
    assert.deepEqual(map('KyberKeyGen', { key_type: '', output_dir: '', key_label: '' }), {});
});

test('Standard and legacy key generators have separate configuration and pools', () => {
    const map = mapper();
    assert.deepEqual(map('KyberKeyGen', { key_type: 'ML-KEM-1024', output_dir: 'C:/PQC',
        key_label: 'key', kyber_variant: 'legacy', output_directory: 'legacy' }),
    { key_type: 'ML-KEM-1024', output_dir: 'C:/PQC', key_label: 'key' });
    assert.deepEqual(map('LegacyBufferKeys', { kyber_variant: 'Kyber1024', output_directory: 'C:/legacy',
        key_type: 'ML-KEM-1024', output_dir: 'C:/PQC' }),
    { kyber_variant: 'Kyber1024' });
    const sandbox = {};
    vm.runInNewContext(shipped('agent_page_chat.js', '_poolBase'), sandbox);
    assert.equal(sandbox._poolBase('KyberKeyGen'), 'kyberkeygen');
    assert.equal(sandbox._poolBase('LegacyBufferKeys'), 'legacybufferkeys');
});

test('Tooltip lookup chooses exact names before punctuation-normalized keys', () => {
    const sandbox = {
        getAgentPurposeMap: () => ({ 'exact:kyberkeygen': 'standard', 'exact:legacybufferkeys': 'legacy',
            kyberkeygen: 'ambiguous fallback' }),
    };
    for (const name of ['normalizeAgentPurposeKey', 'getAgentPurposeForName']) {
        vm.runInNewContext(shipped('acp-canvas-core.js', name), sandbox);
    }
    assert.equal(sandbox.getAgentPurposeForName('KyberKeyGen'), 'standard');
    assert.equal(sandbox.getAgentPurposeForName('LegacyBufferKeys'), 'legacy');
    assert.equal(sandbox.getAgentPurposeForName(' KybERKeyGen '), 'standard');
    assert.equal(sandbox.getAgentPurposeForName('Unknown'), '');
});

test('New and legacy KeyGen keep separate canvas classes and gradients', () => {
    const source = fs.readFileSync(path.join(jsRoot, 'acp-canvas-core.js'), 'utf8').replaceAll('\r\n', '\n');
    const classMap = /const AGENT_TYPE_CLASS_MAP = \{[\s\S]*?\n\};/.exec(source);
    assert.ok(classMap, 'Shipped canvas class map must exist');
    const sandbox = {};
    vm.runInNewContext(classMap[0], sandbox);
    for (const name of ['normalizeAgentTypeName', 'getAgentTypeClass']) {
        vm.runInNewContext(shipped('acp-canvas-core.js', name), sandbox);
    }
    const current = sandbox.getAgentTypeClass('KyberKeyGen');
    const legacy = sandbox.getAgentTypeClass('LegacyBufferKeys');
    assert.ok(current);
    assert.ok(legacy);
    assert.notEqual(current, legacy, 'Legacy and standardized agents must not share a style/cache key');
    assert.equal(sandbox.getAgentTypeClass('legacybufferkeys'), legacy);
    const css = fs.readFileSync(path.join(jsRoot, '../css/agentic_control_panel.css'), 'utf8');
    const styles = [current, legacy].map(agentClass => {
        const matches = [...css.matchAll(new RegExp('\\.canvas-item\\.' + agentClass + '\\s*\\{([^}]*)\\}', 'g'))];
        assert.equal(matches.length, 1, agentClass + ' must have exactly one base style');
        return matches[0][1];
    });
    assert.notEqual(styles[0], styles[1]);
    assert.match(styles[1], /linear-gradient\(135deg, #7B2FBE 0%, #00BFA5 50%, #FFD740 100%\)/);
});

test('All native connectors send their own authenticated session POST in both directions', async () => {
    const requests = [];
    const errors = [];
    const sandbox = {
        getHeaders: () => ({ 'X-CSRFToken': 'csrf-test', 'X-Agent-Session-ID': 'session-one' }),
        fetch: async (url, options) => { requests.push({ url, options }); return { ok: true }; },
        console: { error: (...args) => errors.push(args) },
    };
    for (const name of [...names, 'LegacyBufferKeys']) {
        const fn = 'update' + name + 'Connection';
        vm.runInNewContext(shipped('acp-agent-connectors.js', fn), sandbox);
        for (const direction of ['source', 'target']) {
            for (const action of ['add', 'remove']) {
                await sandbox[fn](name.toLowerCase() + '-7', 'parametrizer-27', action, direction);
                const { url, options } = requests.at(-1);
                assert.equal(url, '/agent/update_' + name.toLowerCase() + '_connection/' + name.toLowerCase() + '-7/');
                assert.equal(options.method, 'POST');
                assert.equal(options.credentials, 'same-origin');
                assert.equal(options.headers['X-CSRFToken'], 'csrf-test');
                assert.equal(options.headers['X-Agent-Session-ID'], 'session-one');
                assert.deepEqual(JSON.parse(options.body), { target_agent: 'parametrizer-27', action, type: direction });
            }
        }
    }
    assert.equal(requests.length, 28);
    assert.deepEqual(errors, []);
});

test('Create Flow resolves exact names and case variants without legacy/new collisions', () => {
    const sandbox = { _DISPLAY_TO_CANONICAL: {} };
    for (const name of ['_canonicalAgentName', '_agentNameKey', '_buildRegistryKeyMap',
        '_resolveCanonicalAgentName']) {
        vm.runInNewContext(shipped('agent_page_chat.js', name), sandbox);
    }
    for (const order of [['KyberKeyGen', 'LegacyBufferKeys'], ['LegacyBufferKeys', 'KyberKeyGen']]) {
        const registry = new Set(order);
        const map = sandbox._buildRegistryKeyMap(registry);
        for (const [display, expected] of [['KyberKeyGen', 'KyberKeyGen'], ['kyberkeygen', 'KyberKeyGen'],
            ['LegacyBufferKeys', 'LegacyBufferKeys'], ['kyber-keygen', 'LegacyBufferKeys'],
            ['Kyber Keygen', 'LegacyBufferKeys'], ['Kyber-KeyGen', 'LegacyBufferKeys'],
            ['kyber_keygen', 'LegacyBufferKeys'], ['legacybufferkeys', 'LegacyBufferKeys']]) {
            assert.equal(sandbox._resolveCanonicalAgentName(display, registry, map), expected);
        }
        assert.equal(sandbox._resolveCanonicalAgentName('kyberkey gen', registry, map), null);
        const standardOnly = new Set(['KyberKeyGen']);
        assert.equal(sandbox._resolveCanonicalAgentName('Kyber-KeyGen', standardOnly,
            sandbox._buildRegistryKeyMap(standardOnly)), null);
    }
});

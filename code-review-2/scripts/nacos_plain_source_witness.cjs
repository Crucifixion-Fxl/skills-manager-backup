'use strict';

// Fixed metadata-only proof. Private source bodies are never fetched or embedded.
const fs = require('node:fs');
const path = require('node:path');
const crypto = require('node:crypto');
const {spawnSync} = require('node:child_process');
const {performance} = require('node:perf_hooks');
const API = 'https://gitlab.addx.ai/api/v4';
const CAPABILITY = 'nacos-plain-source-witness/v1';
const HEAD = '8536a38701471f7cce92ca941a85625c43503b95';
const BASE = 'cf113ae7b00bc63319ec923d0e12681f31ebb106';
const COMMIT = '85beb2a4186b554af3ef9a12a59b74b57ac34b89';
const ROOT = 'f7f8ea673685f0d451b32129a257dc3fe7cd653b';
const DEPENDENCY_SHA = 'ceb1789d4139db0b3f19ed8c16adb34794aa768c8c2e41a278245dce0ff7a4ad';
const LIMITS = Object.freeze({requests: 16, response_bytes: 256 * 1024, http_bytes: 512 * 1024,
  input_bytes: 2 * 1024 * 1024, tar_bytes: 256 * 1024, output_bytes: 16 * 1024, milliseconds: 45000});
// tar_bytes is an unused legacy Budget field, never an archive/read permission.
const freeze = value => {
  if (value && typeof value === 'object') { Object.values(value).forEach(freeze); Object.freeze(value); }
  return value;
};
const PLAIN_PINS = freeze({
  "cicd/apps/gitlab-runner/Chart.yaml": {
    "root_path": "tests/fixtures/nacos_runner_source/repository/cicd/apps/gitlab-runner/Chart.yaml",
    "oid": "907b25f819bf9c51c06e7ea7b383d959d0f1aacc",
    "size": 146,
    "sha256": "9e94e0428a421697255f0ea333b3e1e4cf5d37f77ef0774f5f280b65cb410688"
  },
  "cicd/apps/gitlab-runner/templates/runner-cache-bucket.yaml": {
    "root_path": "tests/fixtures/nacos_runner_source/repository/cicd/apps/gitlab-runner/templates/runner-cache-bucket.yaml",
    "oid": "85c0e4a4762d441d25f325441192451f8e7d2361",
    "size": 2732,
    "sha256": "86f71a3b79171b28b4043ec2345f4d94caa3a13efc88a6132900370c8b091505"
  },
  "cicd/apps/gitlab-runner/templates/runner-token-external-secret.yaml": {
    "root_path": "tests/fixtures/nacos_runner_source/repository/cicd/apps/gitlab-runner/templates/runner-token-external-secret.yaml",
    "oid": "c8d8750625c543c1207afdc8f4ed30c3589fb647",
    "size": 3547,
    "sha256": "80052e6b27ef0d64f38066bd33587f5c378732cd031c258182deb32cd3df9c90"
  },
  "cicd/apps/gitlab-runner/templates/tls-proxy-client-auth.yaml": {
    "root_path": "tests/fixtures/nacos_runner_source/repository/cicd/apps/gitlab-runner/templates/tls-proxy-client-auth.yaml",
    "oid": "dcc1e369eb45874768d55c8d2481a80977bffe26",
    "size": 727,
    "sha256": "ba2d579e1c9a8362469c0c4a05a43d623db96a7b3840b022c9f0614e99e9ce55"
  },
  "cicd/apps/gitlab-runner/templates/tls-proxy-script-cm.yaml": {
    "root_path": "tests/fixtures/nacos_runner_source/repository/cicd/apps/gitlab-runner/templates/tls-proxy-script-cm.yaml",
    "oid": "4b55dd2011e082b36eae0da6a5ff047a0a1349c7",
    "size": 1093,
    "sha256": "045efb2ed9bf499d9aa7e19fe4c131d82c987d30ae8602a176358fcf6fa7b1e7"
  },
  "cicd/apps/gitlab-runner/templates/tls-proxy.yaml": {
    "root_path": "tests/fixtures/nacos_runner_source/repository/cicd/apps/gitlab-runner/templates/tls-proxy.yaml",
    "oid": "21822f647e5c01a83035be13d6fc5f91b2293548",
    "size": 4430,
    "sha256": "3a259bf3d50be85cc228909d531437db6dfcb68fdacb9fe48f113566d14c5498"
  },
  "cicd/apps/gitlab-runner/values-amd64.yaml": {
    "root_path": "tests/fixtures/nacos_runner_source/repository/cicd/apps/gitlab-runner/values-amd64.yaml",
    "oid": "565b7d1ba11152effddc4b9620341d8034682231",
    "size": 2529,
    "sha256": "e8abe78892bf5241e2deb26fb088d38d1bda045a0388ea29686ee97e9f4ea52e"
  },
  "clusters/aws-002497567426-us-tech-service/nacos-validation-runner/ec2nodeclass.yaml": {
    "root_path": "tests/fixtures/nacos_runner_source/repository/clusters/aws-002497567426-us-tech-service/nacos-validation-runner/ec2nodeclass.yaml",
    "oid": "64e4cf6914fee829bebbe864a62f13e3530ea731",
    "size": 1134,
    "sha256": "fb1f7f00c0f792ef02df79d8453d853e4fed491ca01d951fc17e1edbe36d6f5b"
  },
  "clusters/aws-002497567426-us-tech-service/nacos-validation-runner/job-serviceaccount.yaml": {
    "root_path": "tests/fixtures/nacos_runner_source/repository/clusters/aws-002497567426-us-tech-service/nacos-validation-runner/job-serviceaccount.yaml",
    "oid": "0f796b6556502daa4565dcad0abd6dc8e5230d00",
    "size": 193,
    "sha256": "fc7b85e7693b4a79845fc4cf0a3cfe18b7ba40984d84ae1cf54afe7d44997353"
  },
  "clusters/aws-002497567426-us-tech-service/nacos-validation-runner/kustomization.yaml": {
    "root_path": "tests/fixtures/nacos_runner_source/repository/clusters/aws-002497567426-us-tech-service/nacos-validation-runner/kustomization.yaml",
    "oid": "a579fe923da9055733377c509916a8fd3e99ee2d",
    "size": 180,
    "sha256": "65b47ef701e1018bf08e79b8de79540b6ff66dc7558ea2e813dcac6c84ac60bc"
  },
  "clusters/aws-002497567426-us-tech-service/nacos-validation-runner/nodepool.yaml": {
    "root_path": "tests/fixtures/nacos_runner_source/repository/clusters/aws-002497567426-us-tech-service/nacos-validation-runner/nodepool.yaml",
    "oid": "354e4db88453bdb92b3137632e8295d2727e20e1",
    "size": 1239,
    "sha256": "bb3fb1a9ac868c7a3c1518690f59ed133d702d4d99aad478624a442e87361a50"
  },
  "clusters/aws-002497567426-us-tech-service/nacos-validation-runner/runner-token-externalsecret.yaml": {
    "root_path": "tests/fixtures/nacos_runner_source/repository/clusters/aws-002497567426-us-tech-service/nacos-validation-runner/runner-token-externalsecret.yaml",
    "oid": "d64bea47d186ef4531f1d9ff676fe157abdaa8d7",
    "size": 872,
    "sha256": "62ab21eecda0d68b10e30d84fc1e26ec8b7d69c398e3f7c7463beb7578a9602c"
  },
  "clusters/aws-002497567426-us-tech-service/cicd/gitlab-runner/values-override-nacos-validation-amd64.yaml": {
    "root_path": "tests/fixtures/nacos_runner_source/repository/clusters/aws-002497567426-us-tech-service/cicd/gitlab-runner/values-override-nacos-validation-amd64.yaml",
    "oid": "95109a1bda378abbc600a98b8d610934dd111d39",
    "size": 5729,
    "sha256": "319ea9d190a6296848e21408c8f5a48b041f627ae70c3bc65c21a587a51cccdb"
  }
});
const SCOPE_RECORDS = freeze([
  {
    "path": "cicd/apps/gitlab-runner/Chart.yaml",
    "mode": "100644",
    "oid": "907b25f819bf9c51c06e7ea7b383d959d0f1aacc"
  },
  {
    "path": "cicd/apps/gitlab-runner/charts/gitlab-runner-0.80.0.tgz",
    "mode": "100644",
    "oid": "4270f6f4f8d2bd7ad1b9ebb4dc4cae7803239530"
  },
  {
    "path": "cicd/apps/gitlab-runner/files/tls_proxy.py",
    "mode": "100644",
    "oid": "bc83bd9069177d77111c50bfd4cffed42f624ca7"
  },
  {
    "path": "cicd/apps/gitlab-runner/templates/runner-cache-bucket.yaml",
    "mode": "100644",
    "oid": "85c0e4a4762d441d25f325441192451f8e7d2361"
  },
  {
    "path": "cicd/apps/gitlab-runner/templates/runner-token-external-secret.yaml",
    "mode": "100644",
    "oid": "c8d8750625c543c1207afdc8f4ed30c3589fb647"
  },
  {
    "path": "cicd/apps/gitlab-runner/templates/tls-proxy-client-auth.yaml",
    "mode": "100644",
    "oid": "dcc1e369eb45874768d55c8d2481a80977bffe26"
  },
  {
    "path": "cicd/apps/gitlab-runner/templates/tls-proxy-script-cm.yaml",
    "mode": "100644",
    "oid": "4b55dd2011e082b36eae0da6a5ff047a0a1349c7"
  },
  {
    "path": "cicd/apps/gitlab-runner/templates/tls-proxy.yaml",
    "mode": "100644",
    "oid": "21822f647e5c01a83035be13d6fc5f91b2293548"
  },
  {
    "path": "cicd/apps/gitlab-runner/values-amd64-high.yaml",
    "mode": "100644",
    "oid": "2465b68d48dd8f1886af961ebbb368037687f4f1"
  },
  {
    "path": "cicd/apps/gitlab-runner/values-amd64-ultra.yaml",
    "mode": "100644",
    "oid": "db6e84b25db7bd3af2bda30946d2fdcbdd65865c"
  },
  {
    "path": "cicd/apps/gitlab-runner/values-amd64-xhigh.yaml",
    "mode": "100644",
    "oid": "17eaa6de0b80a2c49062608db0e41270aeb84b37"
  },
  {
    "path": "cicd/apps/gitlab-runner/values-amd64.yaml",
    "mode": "100644",
    "oid": "565b7d1ba11152effddc4b9620341d8034682231"
  },
  {
    "path": "cicd/apps/gitlab-runner/values-arm64.yaml",
    "mode": "100644",
    "oid": "f723188576a5f6e9f83b33900b7a7a73451c5ad1"
  },
  {
    "path": "clusters/aws-002497567426-us-tech-service/nacos-validation-runner/ec2nodeclass.yaml",
    "mode": "100644",
    "oid": "64e4cf6914fee829bebbe864a62f13e3530ea731"
  },
  {
    "path": "clusters/aws-002497567426-us-tech-service/nacos-validation-runner/job-serviceaccount.yaml",
    "mode": "100644",
    "oid": "0f796b6556502daa4565dcad0abd6dc8e5230d00"
  },
  {
    "path": "clusters/aws-002497567426-us-tech-service/nacos-validation-runner/kustomization.yaml",
    "mode": "100644",
    "oid": "a579fe923da9055733377c509916a8fd3e99ee2d"
  },
  {
    "path": "clusters/aws-002497567426-us-tech-service/nacos-validation-runner/nodepool.yaml",
    "mode": "100644",
    "oid": "354e4db88453bdb92b3137632e8295d2727e20e1"
  },
  {
    "path": "clusters/aws-002497567426-us-tech-service/nacos-validation-runner/runner-token-externalsecret.yaml",
    "mode": "100644",
    "oid": "d64bea47d186ef4531f1d9ff676fe157abdaa8d7"
  },
  {
    "path": "clusters/aws-002497567426-us-tech-service/cicd/gitlab-runner/values-override-nacos-validation-amd64.yaml",
    "mode": "100644",
    "oid": "95109a1bda378abbc600a98b8d610934dd111d39"
  }
]);
const TREE_CHAIN = freeze([
  [
    "",
    "f7f8ea673685f0d451b32129a257dc3fe7cd653b",
    [
      {
        "name": "cicd",
        "oid": "b0b0b22f6418687ec795ad22b0d932dba74eca04",
        "directory": true
      },
      {
        "name": "clusters",
        "oid": "fbb10f6b9656d021a4a98d7e55ad549331189d5e",
        "directory": true
      }
    ]
  ],
  [
    "cicd",
    "b0b0b22f6418687ec795ad22b0d932dba74eca04",
    [
      {
        "name": "apps",
        "oid": "955085680b3ae3cdf7e3fefd2866e9912ee186e4",
        "directory": true
      }
    ]
  ],
  [
    "cicd/apps",
    "955085680b3ae3cdf7e3fefd2866e9912ee186e4",
    [
      {
        "name": "gitlab-runner",
        "oid": "618804c9fff4750de28f1dce9df5411ef844efe9",
        "directory": true
      }
    ]
  ],
  [
    "clusters",
    "fbb10f6b9656d021a4a98d7e55ad549331189d5e",
    [
      {
        "name": "aws-002497567426-us-tech-service",
        "oid": "ac8bd12313fea3ea943382c853f0c782886f6ded",
        "directory": true
      }
    ]
  ],
  [
    "clusters/aws-002497567426-us-tech-service",
    "ac8bd12313fea3ea943382c853f0c782886f6ded",
    [
      {
        "name": "nacos-validation-runner",
        "oid": "d28a750b9f8470fc683b657d5f2ede358d92d982",
        "directory": true
      },
      {
        "name": "cicd",
        "oid": "9d89fd62e9198ca996870fc4df03271832e343b2",
        "directory": true
      }
    ]
  ],
  [
    "clusters/aws-002497567426-us-tech-service/cicd",
    "9d89fd62e9198ca996870fc4df03271832e343b2",
    [
      {
        "name": "gitlab-runner",
        "oid": "f3901e5138cfc6e27db15823b300c34bf9b6aa3b",
        "directory": true
      }
    ]
  ],
  [
    "clusters/aws-002497567426-us-tech-service/cicd/gitlab-runner",
    "f3901e5138cfc6e27db15823b300c34bf9b6aa3b",
    [
      {
        "name": "values-override-nacos-validation-amd64.yaml",
        "oid": "95109a1bda378abbc600a98b8d610934dd111d39",
        "directory": false
      }
    ]
  ]
]);
const SCOPES = freeze({
  "cicd/apps/gitlab-runner": "618804c9fff4750de28f1dce9df5411ef844efe9",
  "clusters/aws-002497567426-us-tech-service/nacos-validation-runner": "d28a750b9f8470fc683b657d5f2ede358d92d982"
});
const OVERRIDE = "clusters/aws-002497567426-us-tech-service/cicd/gitlab-runner/values-override-nacos-validation-amd64.yaml";

const REASONS = new Set(['BUDGET_EXCEEDED', 'NATIVE_IDENTITY_MISMATCH', 'NATIVE_UNAVAILABLE',
  'RELATED_BINDING_UNAVAILABLE', 'SOURCE_METADATA_UNAVAILABLE', 'ROOT_DATA_UNAVAILABLE',
  'PLAIN_SOURCE_MISMATCH', 'DEPENDENCY_UNAVAILABLE', 'INSTALLATION_UNAVAILABLE', 'WITNESS_UNAVAILABLE']);
const PHASES = new Set(['installation', 'read_meta', 'native_identity', 'related_anchor',
  'source_commit', 'source_tree', 'root_data', 'reconstruct_scopes', 'closing_identity', 'complete']);
const ERROR_CLASSES = new Set(['Error', 'TypeError', 'SyntaxError', 'RangeError', 'ReferenceError']);
const ERROR_CODES = new Set(['ENOENT', 'EACCES', 'EPERM', 'ENOTDIR', 'ELOOP',
  'ERR_INVALID_ARG_TYPE', 'ERR_INVALID_ARG_VALUE', 'ERR_OUT_OF_RANGE']);
const fail = reason => { throw Object.assign(new Error('Plain source unavailable'), {reason}); };
const check = (condition, reason = 'PLAIN_SOURCE_MISMATCH') => { if (!condition) fail(reason); };
const positive = value => Number.isSafeInteger(value) && value > 0;
const sha256 = bytes => crypto.createHash('sha256').update(bytes).digest('hex');
const oid = (kind, bytes) => crypto.createHash('sha1').update(`${kind} ${bytes.length}\0`).update(bytes).digest('hex');
const utf8 = bytes => new TextDecoder('utf-8', {fatal: true, ignoreBOM: true}).decode(bytes);
let verifiedCommon, dependencyBytes = 0;
function regular(file, maximum, charged) {
  check(fs.realpathSync(file) === file && !fs.lstatSync(file).isSymbolicLink(), 'DEPENDENCY_UNAVAILABLE');
  const fd = fs.openSync(file, fs.constants.O_RDONLY | fs.constants.O_NOFOLLOW);
  try {
    const stat = fs.fstatSync(fd);
    check(stat.isFile() && stat.size >= 0 && stat.size <= maximum && (stat.mode & 0o022) === 0,
      'DEPENDENCY_UNAVAILABLE');
    charged(stat.size);
    const bytes = fs.readFileSync(fd);
    check(bytes.length === stat.size, 'DEPENDENCY_UNAVAILABLE'); return bytes;
  } finally { fs.closeSync(fd); }
}
function common() {
  if (verifiedCommon) return verifiedCommon;
  check(fs.realpathSync(__dirname) === __dirname, 'DEPENDENCY_UNAVAILABLE');
  const target = path.join(__dirname, 'nacos_archive_witness.cjs');
  const bytes = regular(target, 65536, n => { dependencyBytes += n; });
  check(sha256(bytes) === DEPENDENCY_SHA, 'DEPENDENCY_UNAVAILABLE');
  // No module code loads before its fixed implementation hash is checked.
  verifiedCommon = require(target);
  check(Object.keys(LIMITS).every(k => verifiedCommon.LIMITS[k] === LIMITS[k])
    && Object.keys(verifiedCommon.LIMITS).length === Object.keys(LIMITS).length, 'DEPENDENCY_UNAVAILABLE');
  return verifiedCommon;
}
function headers(bytes) { return common().headers(bytes); }
const treeEndpoint = p => `/projects/419/repository/tree?ref=${COMMIT}&path=${encodeURIComponent(p)}&per_page=100&page=1`;
function diagnostic(phase, error) {
  let name = 'UNKNOWN', code = 'UNKNOWN';
  try {
    const candidateName = error?.name, candidateCode = error?.code;
    if (ERROR_CLASSES.has(candidateName)) name = candidateName;
    if (ERROR_CODES.has(candidateCode)) code = candidateCode;
  } catch { /* No arbitrary exception fields are published. */ }
  return {phase: PHASES.has(phase) ? phase : 'UNKNOWN', error_class: name, error_code: code};
}
function rootData(data, meta, budget, pins = PLAIN_PINS) {
  const c = common();
  check(Array.isArray(meta.files) && meta.files.length === 55 && meta.file_count === 55
    && new Set(meta.files.map(x => x?.id)).size === 55 && new Set(meta.files.map(x => x?.path)).size === 55,
    'ROOT_DATA_UNAVAILABLE');
  const result = new Map();
  for (const [source, pin] of Object.entries(pins)) {
    const name = pin.root_path;
    const file = meta.files.find(x => x.path === name);
    check(file && positive(file.id) && file.old_path === name && file.status === 'new'
      && file.content_status === 'available' && file.truncated === false
      && /^[a-f0-9]{64}$/.test(file.diff_sha256 || ''), 'ROOT_DATA_UNAVAILABLE');
    const safeName = name.replace(/\//g, '-').replace(/[^a-zA-Z0-9._-]/g, '_');
    check(file.diff_file === `diffs/${String(file.id).padStart(6, '0')}-${safeName}.diff`, 'ROOT_DATA_UNAVAILABLE');
    const raw = c.safeRead(data, file.diff_file, 256 * 1024, budget);
    check(raw.length === file.diff_bytes && sha256(raw) === file.diff_sha256, 'ROOT_DATA_UNAVAILABLE');
    const bytes = c.addedFile(raw, name, pin.oid);
    budget.charge('decoded', bytes.length);
    check(bytes.length === pin.size && sha256(bytes) === pin.sha256 && oid('blob', bytes) === pin.oid,
      'PLAIN_SOURCE_MISMATCH');
    result.set(source, bytes);
  }
  return result;
}
function recordsWithBodies(bodies, pins = PLAIN_PINS, records = SCOPE_RECORDS) {
  check(bodies instanceof Map && bodies.size === Object.keys(pins).length, 'PLAIN_SOURCE_MISMATCH');
  const seen = new Set();
  const result = records.map(record => {
    check(record && typeof record.path === 'string' && !seen.has(record.path)
      && record.mode === '100644' && /^[a-f0-9]{40}$/.test(record.oid), 'PLAIN_SOURCE_MISMATCH');
    seen.add(record.path);
    const pin = pins[record.path];
    if (!pin) return {...record}; // Only fixed metadata; no body for the six other objects.
    const bytes = bodies.get(record.path);
    check(Buffer.isBuffer(bytes) && bytes.length === pin.size && sha256(bytes) === pin.sha256
      && oid('blob', bytes) === pin.oid && record.oid === pin.oid, 'PLAIN_SOURCE_MISMATCH');
    return {...record, oid: oid('blob', bytes)};
  });
  check([...bodies.keys()].every(p => Object.hasOwn(pins, p))
    && Object.keys(pins).every(p => seen.has(p)), 'PLAIN_SOURCE_MISMATCH');
  return result;
}
function scopeTree(records, prefix) {
  check(typeof prefix === 'string' && prefix.split('/').every(p => /^[A-Za-z0-9_.-]+$/.test(p)
    && p !== '.' && p !== '..'), 'PLAIN_SOURCE_MISMATCH');
  const root = new Map(); let count = 0;
  for (const item of records) {
    check(item && typeof item.path === 'string' && item.mode === '100644'
      && /^[a-f0-9]{40}$/.test(item.oid), 'PLAIN_SOURCE_MISMATCH');
    if (!item.path.startsWith(prefix + '/')) continue;
    const parts = item.path.slice(prefix.length + 1).split('/');
    check(parts.every(p => /^[A-Za-z0-9_.-]+$/.test(p) && p !== '.' && p !== '..'), 'PLAIN_SOURCE_MISMATCH');
    let node = root;
    for (let i = 0; i < parts.length; i++) {
      const name = parts[i], last = i === parts.length - 1;
      if (last) { check(!node.has(name), 'PLAIN_SOURCE_MISMATCH'); node.set(name, {oid: item.oid}); }
      else {
        if (!node.has(name)) node.set(name, new Map());
        check(node.get(name) instanceof Map, 'PLAIN_SOURCE_MISMATCH'); node = node.get(name);
      }
    }
    count++;
  }
  check(count > 0, 'PLAIN_SOURCE_MISMATCH');
  function encode(node) {
    const entries = [...node].map(([name, value]) => value instanceof Map
      ? {name, directory: true, oid: oid('tree', encode(value))}
      : {name, directory: false, oid: value.oid});
    entries.sort((a, b) => Buffer.compare(Buffer.from(a.name + (a.directory ? '/' : '')),
      Buffer.from(b.name + (b.directory ? '/' : ''))));
    return Buffer.concat(entries.map(v => Buffer.concat([Buffer.from(`${v.directory ? '40000' : '100644'} ${v.name}\0`),
      Buffer.from(v.oid, 'hex')])));
  }
  const bytes = encode(root);
  return {path: prefix, oid: oid('tree', bytes), size: bytes.length, sha256: sha256(bytes), blob_records: count};
}
function reconstruct(bodies, budget, pins = PLAIN_PINS, records = SCOPE_RECORDS, scopes = SCOPES) {
  const actual = recordsWithBodies(bodies, pins, records);
  const results = Object.entries(scopes).map(([prefix, expected]) => {
    const value = scopeTree(actual, prefix);
    check(value.oid === expected, 'PLAIN_SOURCE_MISMATCH'); budget.charge('metadata', value.size); return value;
  });
  return {scopes: results, objects: Object.entries(pins).map(([source, pin]) => ({source_path: source,
    root_path: pin.root_path, mode: '100644', type: 'blob', source_blob_oid: pin.oid,
    root_blob_oid: oid('blob', bodies.get(source)), bytes: bodies.get(source).length,
    sha256: sha256(bodies.get(source))}))};
}
function prove(meta, data, env, budget, get) {
  const c = common();
  budget.phase = 'native_identity';
  const job = c.authenticate(meta, env, get);
  check(job.pipeline.id === 340125, 'NATIVE_IDENTITY_MISMATCH');
  budget.phase = 'related_anchor';
  const anchor = c.relatedAnchor(get);
  budget.phase = 'source_commit';
  const commit = c.commitObject(get(`/projects/419/repository/commits/${COMMIT}`, 'read').value, ROOT, COMMIT);
  budget.charge('metadata', commit.length);
  budget.phase = 'source_tree';
  const trees = [];
  for (const [prefix, expected, children] of TREE_CHAIN) {
    const reply = get(treeEndpoint(prefix), 'read'); c.page(reply.value, reply.headers, 1, 1);
    let raw;
    for (const child of children) raw = c.treeObject(reply.value, expected, child.name, child.oid, child.directory, prefix);
    budget.charge('metadata', raw.length);
    trees.push({path: prefix, oid: expected, size: raw.length, sha256: sha256(raw)});
  }
  budget.phase = 'root_data';
  const bodies = rootData(data, meta, budget);
  check(bodies.size === 13 && [...bodies.values()].reduce((sum, b) => sum + b.length, 0) === 24551,
    'PLAIN_SOURCE_MISMATCH');
  budget.phase = 'reconstruct_scopes';
  const proof = reconstruct(bodies, budget);
  const override = proof.objects.find(x => x.source_path === OVERRIDE);
  check(override?.source_blob_oid === '95109a1bda378abbc600a98b8d610934dd111d39', 'PLAIN_SOURCE_MISMATCH');
  budget.phase = 'closing_identity';
  checkJob(get('/job', 'job').value, env, job); checkMr(get('/projects/1055/merge_requests/424', 'read').value);
  budget.charge('finish'); budget.phase = 'complete';
  return {status: 'ok', capability: CAPABILITY, coverage: 'fixed_13_plain_objects_only',
    root_execution: {project_id: 1055, mr_iid: 424, job_id: job.id, pipeline_id: job.pipeline.id, base_sha: BASE, head_sha: HEAD},
    native_anchor: anchor, commit: {oid: COMMIT, tree: ROOT, size: commit.length, sha256: sha256(commit)}, trees,
    ...proof, verified_objects: 13, verified_bytes: 24551,
    private_419_body_requests: 0, candidate_code_executed: false, formal_review_pass: false, runtime_verified: false,
    not_covered: ['archive_and_29_members', 'other_source_bodies', 'upstream_publisher_identity', 'helm_render', 'deployment', 'business_acceptance']};
}
function main() {
  const started = performance.now(); let budget, result;
  try {
    const c = common();
    budget = new c.Budget(); budget.started = started;
    // These bytes were consumed before Budget existed. Retain their cost even
    // when the first deadline check rejects startup; do not report zero input.
    budget.usage.input_bytes = dependencyBytes;
    budget.charge('implementation');
    const env = process.env;
    check(process.argv.length === 2 && /^[a-f0-9]{40}$/.test(env.NACOS_WITNESS_SKILLS_SHA || '')
      && /^[a-f0-9]{64}$/.test(env.NACOS_WITNESS_HELPER_SHA || ''), 'INSTALLATION_UNAVAILABLE');
    const helper = regular(__filename, 65536, n => budget.charge('implementation', n));
    check(sha256(helper) === env.NACOS_WITNESS_HELPER_SHA, 'INSTALLATION_UNAVAILABLE');
    check(typeof env.CI_PROJECT_DIR === 'string' && path.isAbsolute(env.CI_PROJECT_DIR)
      && fs.realpathSync(env.CI_PROJECT_DIR) === env.CI_PROJECT_DIR, 'INSTALLATION_UNAVAILABLE');
    const data = path.join(env.CI_PROJECT_DIR, '.code-review/work/review-data');
    check(env.REVIEW_DATA_DIR === data, 'INSTALLATION_UNAVAILABLE');
    budget.phase = 'read_meta';
    const meta = JSON.parse(utf8(c.safeRead(data, 'meta.json', 256 * 1024, budget)));
    result = prove(meta, data, env, budget, (endpoint, auth) => nativeGet(endpoint, auth, env, budget));
    result.producer = {skills_sha: env.NACOS_WITNESS_SKILLS_SHA, helper_sha256: sha256(helper),
      dependency_sha256: DEPENDENCY_SHA};
  } catch (error) {
    let reason = 'WITNESS_UNAVAILABLE';
    try {
      const candidateReason = error?.reason;
      const value = candidateReason === 'PUBLIC_DATA_UNAVAILABLE' ? 'ROOT_DATA_UNAVAILABLE' : candidateReason;
      if (REASONS.has(value)) reason = value;
    } catch { /* Never disclose the exception object. */ }
    result = {status: 'unknown', capability: CAPABILITY, reason, diagnostic: diagnostic(budget?.phase || 'installation', error)};
  }
  result.budget = budget ? budget.receipt() : {limits: LIMITS,
    usage: {requests: 0, http_bytes: 0, input_bytes: dependencyBytes, milliseconds: Math.ceil(performance.now() - started)}};
  let output = JSON.stringify(result);
  if (Buffer.byteLength(output) > LIMITS.output_bytes) output = JSON.stringify({status: 'unknown', capability: CAPABILITY,
    reason: 'BUDGET_EXCEEDED', diagnostic: diagnostic(budget?.phase || 'installation'), budget: result.budget});
  process.stdout.write(output + '\n');
}
if (require.main === module) main();
module.exports = {get Budget() { return common().Budget; }, LIMITS, HEAD, BASE, COMMIT, ROOT, DEPENDENCY_SHA,
  PLAIN_PINS, SCOPE_RECORDS, TREE_CHAIN, SCOPES, OVERRIDE, sha256, oid, headers, nativeGet, diagnostic,
  rootData, recordsWithBodies, scopeTree, reconstruct, prove};

function nativeGet(endpoint, auth, env, budget) {
  // No URL, project, ref, path or header can be supplied by the model or MR.
  check(endpoint === '/job' || /^\/projects\/1055\/(?:pipelines\/[1-9][0-9]*|merge_requests\/424)$/.test(endpoint)
    || endpoint === '/projects/1382/issues/7'
    || /^\/projects\/1382\/issues\/7\/related_merge_requests\?per_page=100&page=[12]$/.test(endpoint)
    || endpoint === `/projects/419/repository/commits/${COMMIT}`
    || TREE_CHAIN.some(([p]) => endpoint === treeEndpoint(p)), 'NATIVE_UNAVAILABLE');
  const token = auth === 'job' ? env.CI_JOB_TOKEN : env.MR_USER_TOKEN;
  check(['job', 'read'].includes(auth) && typeof token === 'string' && token.length > 0
    && token.length <= 8192 && !/[\x00-\x20\x7f]/.test(token), 'NATIVE_UNAVAILABLE');
  budget.charge('request');
  const seconds = Math.min(5, budget.remaining() / 1000);
  const escaped = token.replace(/\\/g, '\\\\').replace(/"/g, '\\"');
  const result = spawnSync('/usr/bin/curl', ['--disable', '--silent', '--show-error', '--request', 'GET',
    '--connect-timeout', '3', '--max-time', String(seconds), '--proto', '=https', '--max-redirs', '0',
    '--max-filesize', String(LIMITS.response_bytes), '--cacert', '/etc/ssl/certs/ca-certificates.crt',
    '--dump-header', '-', '--config', '-', '--write-out', '\n%{http_code}', API + endpoint], {
    input: Buffer.from(`header = "${auth === 'job' ? 'JOB-TOKEN' : 'PRIVATE-TOKEN'}: ${escaped}"\n`, 'utf8'),
    encoding: 'buffer', maxBuffer: LIMITS.response_bytes, timeout: Math.max(1, Math.min(7000, Math.floor(budget.remaining()))),
    env: {PATH: '/usr/local/bin:/usr/bin:/bin', HOME: '/nonexistent'},
  });
  const output = Buffer.isBuffer(result.stdout) ? result.stdout : Buffer.alloc(0);
  const stderr = Buffer.isBuffer(result.stderr) ? result.stderr : Buffer.alloc(0);
  budget.charge('http', output.length + stderr.length);
  check(output.length + stderr.length <= LIMITS.response_bytes, 'BUDGET_EXCEEDED');
  check(result.status === 0 && !result.error && Buffer.isBuffer(result.stdout) && Buffer.isBuffer(result.stderr)
    && stderr.length === 0
    && output.subarray(-4).equals(Buffer.from('\n200')), 'NATIVE_UNAVAILABLE');
  const boundary = output.indexOf(Buffer.from('\r\n\r\n'));
  check(boundary > 0, 'NATIVE_UNAVAILABLE');
  const h = headers(output.subarray(0, boundary + 4));
  let value;
  try { value = JSON.parse(utf8(output.subarray(boundary + 4, -4))); } catch { fail('NATIVE_UNAVAILABLE'); }
  check(value !== null && typeof value === 'object', 'NATIVE_UNAVAILABLE');
  return {value, headers: h};
}

function checkMr(mr) {
  check(mr?.project_id === 1055 && mr.iid === 424 && mr.source_project_id === 1055 && mr.target_project_id === 1055
    && mr.state === 'opened' && mr.source_branch === 'fix/nacos-runner-fixed-context' && mr.target_branch === 'main'
    && mr.sha === HEAD && mr.diff_refs?.head_sha === HEAD && mr.diff_refs?.base_sha === BASE
    && mr.web_url === 'https://gitlab.addx.ai/engineering/ci-templates/-/merge_requests/424', 'NATIVE_IDENTITY_MISMATCH');
}
function checkJob(job, env, previous) {
  check(positive(job?.id) && String(job.id) === env.CI_JOB_ID && job.name === 'global:code-review'
    && job.status === 'running' && job.tag === false && job.ref === 'refs/merge-requests/424/head'
    && job.commit?.id === HEAD && job.pipeline?.project_id === 1055 && positive(job.pipeline.id)
    && String(job.pipeline.id) === env.CI_PIPELINE_ID && job.pipeline.sha === HEAD && job.pipeline.ref === job.ref
    && (job.project?.id === undefined || job.project.id === 1055)
    && (!previous || previous.id === job.id && previous.pipeline.id === job.pipeline.id), 'NATIVE_IDENTITY_MISMATCH');
}

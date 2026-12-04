'use strict';

// Independent, fixed-case evidence. Never imports or executes candidate code.
const fs = require('node:fs');
const path = require('node:path');
const crypto = require('node:crypto');
const zlib = require('node:zlib');
const {spawnSync} = require('node:child_process');
const {performance} = require('node:perf_hooks');
const API = 'https://gitlab.addx.ai/api/v4';
const CAPABILITY = 'nacos-archive-witness/v1';
const HEAD = '8536a38701471f7cce92ca941a85625c43503b95';
const BASE = 'cf113ae7b00bc63319ec923d0e12681f31ebb106';
const COMMIT = '85beb2a4186b554af3ef9a12a59b74b57ac34b89';
const ROOT = 'f7f8ea673685f0d451b32129a257dc3fe7cd653b';
const BLOB = '4270f6f4f8d2bd7ad1b9ebb4dc4cae7803239530';
const PACKAGE_SHA = 'e7e92bec5f17a960da52a35b5868591fd987106bf4c8c2a0d7987c782e9426db';
const PREFIX = 'tests/fixtures/nacos_runner_source/';
const CARRIER = PREFIX + 'gitlab-runner-0.80.0.tgz.base64';
const MIRRORS = PREFIX + 'archive-members/';
const ROOT_PINS = Object.freeze({
  "tests/fixtures/nacos_runner_source/archive-members/gitlab-runner/.gitlab-ci.yml.fixture": "00dbb69ee16364559d24272ba8cb24a2f166de3a",
  "tests/fixtures/nacos_runner_source/archive-members/gitlab-runner/.gitlab/branch.release.yml.fixture": "e5dfc38cdfd033cbb9d580b9334771cce69eb873",
  "tests/fixtures/nacos_runner_source/archive-members/gitlab-runner/.gitlab/changelog.yml.fixture": "b37c90f9ee9b2fd6fa5891220014d19f8a6a557b",
  "tests/fixtures/nacos_runner_source/archive-members/gitlab-runner/.gitlab/merge.release.yml.fixture": "18bc7e70c4ba528e25f9c60009e113badfd211d8",
  "tests/fixtures/nacos_runner_source/archive-members/gitlab-runner/.helmignore.fixture": "48ba9d625b04d4120cd89da3d84d2ad4c9305046",
  "tests/fixtures/nacos_runner_source/archive-members/gitlab-runner/CHANGELOG.md.fixture": "28d70b6fd37994e89d0ad9420e0a034499abdb1c",
  "tests/fixtures/nacos_runner_source/archive-members/gitlab-runner/CONTRIBUTING.md.fixture": "1b0e260722ad16305aca28b82965ec2e9b694ab5",
  "tests/fixtures/nacos_runner_source/archive-members/gitlab-runner/Chart.yaml.fixture": "a1cee9565638d182750fc1280a7357c0e8e26a9d",
  "tests/fixtures/nacos_runner_source/archive-members/gitlab-runner/DEVELOPMENT.md.fixture": "ddb186b7c7585fdf451776a3882ce7c80d22e96c",
  "tests/fixtures/nacos_runner_source/archive-members/gitlab-runner/LICENSE.fixture": "cedef3bcd4a3cef887da25998e32023737a4d9cf",
  "tests/fixtures/nacos_runner_source/archive-members/gitlab-runner/Makefile.fixture": "4231de18d8659d5744434a3e7c0c3b3c6e5b3c6a",
  "tests/fixtures/nacos_runner_source/archive-members/gitlab-runner/NOTICE.fixture": "aa3eb4d3dbb068ab48a93c7a408e576edfaff8b8",
  "tests/fixtures/nacos_runner_source/archive-members/gitlab-runner/README.md.fixture": "3c308b10770855b5554757a720bc90228da60136",
  "tests/fixtures/nacos_runner_source/archive-members/gitlab-runner/templates/NOTES.txt.fixture": "dedc24eeff187de9afd83e8b7cb16eed0d475cd1",
  "tests/fixtures/nacos_runner_source/archive-members/gitlab-runner/templates/_env_vars.tpl.fixture": "d984e9f9583b1f87f582e01db742d9674905e9d2",
  "tests/fixtures/nacos_runner_source/archive-members/gitlab-runner/templates/_helpers.tpl.fixture": "cb44089443ac10d07055fdab4a3df06bedb5deb9",
  "tests/fixtures/nacos_runner_source/archive-members/gitlab-runner/templates/configmap.yaml.fixture": "a37bef357638988fb039c28cd4e55fcf640d95d5",
  "tests/fixtures/nacos_runner_source/archive-members/gitlab-runner/templates/deployment.yaml.fixture": "8c42d78472c083d3433bcd25070e2625043f7e1b",
  "tests/fixtures/nacos_runner_source/archive-members/gitlab-runner/templates/extra-manifests.yaml.fixture": "2855904ec7e45c9ea9f6ddd69d370c8d89a0d4cf",
  "tests/fixtures/nacos_runner_source/archive-members/gitlab-runner/templates/hpa.yaml.fixture": "14ecee4242d90c03f990da72a776d5aaccc072c3",
  "tests/fixtures/nacos_runner_source/archive-members/gitlab-runner/templates/ingress-session-server.yaml.fixture": "7df2fa4c1928e160d95892dca0246289f5d56305",
  "tests/fixtures/nacos_runner_source/archive-members/gitlab-runner/templates/role-binding.yaml.fixture": "7ad16b0d126ffa16e866ba860ba2b429f708ab6c",
  "tests/fixtures/nacos_runner_source/archive-members/gitlab-runner/templates/role.yaml.fixture": "5d957c685d1f1cfc4c701ce996dd6391b183db31",
  "tests/fixtures/nacos_runner_source/archive-members/gitlab-runner/templates/secrets.yaml.fixture": "7715394af8d528d3a6d34867b0b8a3d840a9bedd",
  "tests/fixtures/nacos_runner_source/archive-members/gitlab-runner/templates/service-account.yaml.fixture": "88d4dcb8f317a134c7c8470d2b50dd49f12ea1c3",
  "tests/fixtures/nacos_runner_source/archive-members/gitlab-runner/templates/service-session-server.yaml.fixture": "16553eeb329b3522cbaf77b8e552c29c591d37fc",
  "tests/fixtures/nacos_runner_source/archive-members/gitlab-runner/templates/service.yaml.fixture": "bcce9ccf2896858f4825956b47b555f01ea0eaab",
  "tests/fixtures/nacos_runner_source/archive-members/gitlab-runner/templates/servicemonitor.yaml.fixture": "0a0257661e3ed5297c6208c8b7b456e9d248d1ff",
  "tests/fixtures/nacos_runner_source/archive-members/gitlab-runner/values.yaml.fixture": "fe52cd66413316c55ed7956001fd181ebf246804",
  "tests/fixtures/nacos_runner_source/gitlab-runner-0.80.0.tgz.base64": "71037410ccde263afa081a2a1ec331b36b7b8379"
});
const TREE_CHAIN = Object.freeze([
  ['', ROOT, 'cicd', 'b0b0b22f6418687ec795ad22b0d932dba74eca04'],
  ['cicd', 'b0b0b22f6418687ec795ad22b0d932dba74eca04', 'apps', '955085680b3ae3cdf7e3fefd2866e9912ee186e4'],
  ['cicd/apps', '955085680b3ae3cdf7e3fefd2866e9912ee186e4', 'gitlab-runner', '618804c9fff4750de28f1dce9df5411ef844efe9'],
  ['cicd/apps/gitlab-runner', '618804c9fff4750de28f1dce9df5411ef844efe9', 'charts', '626858179073dc49d3ebf5b42815d1fe39d67e42'],
  ['cicd/apps/gitlab-runner/charts', '626858179073dc49d3ebf5b42815d1fe39d67e42', 'gitlab-runner-0.80.0.tgz', BLOB],
]);
const LIMITS = Object.freeze({requests: 16, response_bytes: 256 * 1024, http_bytes: 512 * 1024,
  input_bytes: 2 * 1024 * 1024, tar_bytes: 256 * 1024, output_bytes: 16 * 1024, milliseconds: 45000});
const REASONS = new Set(['BUDGET_EXCEEDED', 'NATIVE_IDENTITY_MISMATCH', 'NATIVE_UNAVAILABLE',
  'RELATED_BINDING_UNAVAILABLE', 'SOURCE_METADATA_UNAVAILABLE', 'PUBLIC_DATA_UNAVAILABLE',
  'PACKAGE_MISMATCH', 'INSTALLATION_UNAVAILABLE', 'WITNESS_UNAVAILABLE']);
const PHASES = new Set(['installation', 'read_meta', 'native_identity', 'related_anchor',
  'source_commit', 'source_tree', 'public_data', 'decode_carrier', 'verify_archive', 'closing_identity', 'complete']);
const ERROR_CLASSES = new Set(['Error', 'TypeError', 'SyntaxError', 'RangeError', 'ReferenceError']);
const ERROR_CODES = new Set(['ENOENT', 'EACCES', 'EPERM', 'ENOTDIR', 'ELOOP',
  'ERR_INVALID_ARG_TYPE', 'ERR_INVALID_ARG_VALUE', 'ERR_OUT_OF_RANGE']);
function diagnostic(phase, error) {
  let name = 'UNKNOWN', code = 'UNKNOWN';
  try {
    const candidateName = error?.name, candidateCode = error?.code;
    if (ERROR_CLASSES.has(candidateName)) name = candidateName;
    if (ERROR_CODES.has(candidateCode)) code = candidateCode;
  } catch { /* Never inspect or retain an exception message, stack or arbitrary property. */ }
  return {phase: PHASES.has(phase) ? phase : 'UNKNOWN', error_class: name, error_code: code};
}
const fail = reason => { throw Object.assign(new Error('Witness unavailable'), {reason}); };
const check = (value, reason = 'WITNESS_UNAVAILABLE') => { if (!value) fail(reason); };
const sha256 = bytes => crypto.createHash('sha256').update(bytes).digest('hex');
const oid = (kind, bytes) => crypto.createHash('sha1').update(`${kind} ${bytes.length}\0`).update(bytes).digest('hex');
const isOid = value => typeof value === 'string' && /^[a-f0-9]{40}$/.test(value);
const positive = value => Number.isSafeInteger(value) && value > 0;
const utf8 = bytes => new TextDecoder('utf-8', {fatal: true, ignoreBOM: true}).decode(bytes);

class Budget {
  constructor(now = () => performance.now()) {
    this.now = now; this.started = now(); this.usage = {requests: 0, http_bytes: 0, input_bytes: 0};
    this.phase = 'installation';
  }
  remaining() { return LIMITS.milliseconds - (this.now() - this.started); }
  charge(kind, bytes = 0) {
    check(this.remaining() > 0 && Number.isSafeInteger(bytes) && bytes >= 0, 'BUDGET_EXCEEDED');
    if (kind === 'request') this.usage.requests++;
    if (kind === 'http') this.usage.http_bytes += bytes;
    if (kind !== 'request') this.usage.input_bytes += bytes;
    check(this.usage.requests <= LIMITS.requests && this.usage.http_bytes <= LIMITS.http_bytes
      && this.usage.input_bytes <= LIMITS.input_bytes, 'BUDGET_EXCEEDED');
  }
  receipt() { return {limits: LIMITS, usage: {...this.usage, milliseconds: Math.ceil(this.now() - this.started)}}; }
}

function headers(raw) {
  const text = raw.toString('ascii');
  check(raw.every(x => x === 9 || x === 10 || x === 13 || x >= 32 && x < 127)
    && /^HTTP\/(?:1\.[01]|2|3) 200[^\r\n]*\r\n/.test(text), 'NATIVE_UNAVAILABLE');
  const lines = text.split('\r\n');
  check(lines.slice(-2).every(x => x === '') && !lines.slice(1, -2).some(x => x.startsWith('HTTP/')), 'NATIVE_UNAVAILABLE');
  const result = {};
  for (const line of lines.slice(1, -2)) {
    const match = /^([a-zA-Z0-9-]+):[ \t]*(.*)$/.exec(line);
    check(match, 'NATIVE_UNAVAILABLE');
    const key = match[1].toLowerCase();
    if (['x-page', 'x-per-page', 'x-next-page', 'x-total', 'x-total-pages', 'content-type'].includes(key)) {
      check(!Object.hasOwn(result, key), 'NATIVE_UNAVAILABLE'); result[key] = match[2];
    }
  }
  check(/^application\/json(?:;|$)/.test(result['content-type'] || ''), 'NATIVE_UNAVAILABLE');
  return result;
}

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

const treeEndpoint = p => `/projects/419/repository/tree?ref=${COMMIT}&path=${encodeURIComponent(p)}&per_page=100&page=1`;
function page(value, h, number, maximum) {
  check(Array.isArray(value) && value.length <= 100 && h['x-page'] === String(number)
    && h['x-per-page'] === '100' && /^[1-9][0-9]*$/.test(h['x-total-pages'] || ''), 'SOURCE_METADATA_UNAVAILABLE');
  const total = Number(h['x-total-pages']);
  const rows = Number(h['x-total']);
  check(/^[1-9][0-9]*$/.test(h['x-total'] || '') && Number.isSafeInteger(rows)
    && total === Math.ceil(rows / 100) && total <= maximum && number <= total
    && value.length === (number < total ? 100 : rows - 100 * (total - 1))
    && h['x-next-page'] === (number < total ? String(number + 1) : ''),
    'SOURCE_METADATA_UNAVAILABLE');
  return total;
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
function authenticate(meta, env, get) {
  check(env.CI_PROJECT_ID === '1055' && env.CI_PROJECT_PATH === 'engineering/ci-templates'
    && env.CI_PIPELINE_SOURCE === 'merge_request_event' && env.CI_MERGE_REQUEST_EVENT_TYPE === 'detached'
    && env.CI_MERGE_REQUEST_IID === '424' && env.CI_COMMIT_SHA === HEAD
    && (!env.CI_MERGE_REQUEST_SOURCE_BRANCH_SHA || env.CI_MERGE_REQUEST_SOURCE_BRANCH_SHA === HEAD), 'NATIVE_IDENTITY_MISMATCH');
  const m = meta?.mr_context;
  check(meta?.schema_version === 2 && meta.project_id === 1055 && String(meta.mr_iid) === '424'
    && meta.scope?.status === 'complete' && meta.scope.base_sha === BASE && meta.scope.head_sha === HEAD
    && m?.status === 'verified' && m.source === 'gitlab-api' && m.project_id === 1055 && m.mr_iid === 424
    && m.source_project_id === 1055 && m.target_project_id === 1055 && m.project_path === env.CI_PROJECT_PATH
    && m.source_branch === 'fix/nacos-runner-fixed-context' && m.target_branch === 'main'
    && m.base_sha === BASE && m.head_sha === HEAD, 'NATIVE_IDENTITY_MISMATCH');
  const job = get('/job', 'job').value; checkJob(job, env);
  const pipeline = get(`/projects/1055/pipelines/${job.pipeline.id}`, 'read').value;
  check(pipeline?.id === job.pipeline.id && pipeline.project_id === 1055 && pipeline.sha === HEAD
    && pipeline.source === 'merge_request_event' && pipeline.ref === job.ref, 'NATIVE_IDENTITY_MISMATCH');
  checkMr(get('/projects/1055/merge_requests/424', 'read').value);
  return job;
}

function relatedAnchor(get) {
  const issue = get('/projects/1382/issues/7', 'read').value;
  check(issue?.project_id === 1382 && issue.iid === 7 && issue.state === 'opened'
    && issue.web_url === 'https://gitlab.addx.ai/DEV/nacos/-/issues/7'
    && Array.isArray(issue.assignees) && issue.assignees.length === 1 && issue.assignees[0].id === 277,
    'RELATED_BINDING_UNAVAILABLE');
  const all = []; let total, rowTotal;
  for (let n = 1; n <= 2; n++) {
    const reply = get(`/projects/1382/issues/7/related_merge_requests?per_page=100&page=${n}`, 'read');
    const pages = page(reply.value, reply.headers, n, 2);
    check(total === undefined || pages === total && Number(reply.headers['x-total']) === rowTotal, 'RELATED_BINDING_UNAVAILABLE');
    total = pages; rowTotal = Number(reply.headers['x-total']);
    all.push(...reply.value); if (n === total) break;
  }
  check(all.length === rowTotal && all.every(x => positive(x?.id)) && new Set(all.map(x => x.id)).size === all.length, 'RELATED_BINDING_UNAVAILABLE');
  const current = all.filter(x => x.project_id === 1055 && x.iid === 424);
  const source = all.filter(x => x.project_id === 419 && x.iid === 3621);
  check(current.length === 1 && current[0].sha === HEAD && source.length === 1, 'RELATED_BINDING_UNAVAILABLE');
  const mr = source[0];
  check(mr.state === 'merged' && mr.source_project_id === 419 && mr.target_project_id === 419
    && mr.target_branch === 'master' && mr.sha === 'db4fb778d24b90371a7194524161a0b8bc0f641b'
    && mr.merge_commit_sha === COMMIT, 'RELATED_BINDING_UNAVAILABLE');
  return {issue_project: 1382, issue_iid: 7, related_mr: 3621, related_project: 419, merge_commit_sha: COMMIT};
}

function commitObject(value, root, expected) {
  const validName = s => typeof s === 'string' && s.length > 0 && Buffer.byteLength(s) <= 256 && !/[\x00-\x1f\x7f<>]/.test(s);
  check(value?.id === expected && isOid(root) && Array.isArray(value.parent_ids) && value.parent_ids.length === 2
    && value.parent_ids.every(isOid) && typeof value.message === 'string' && Buffer.byteLength(value.message) <= 8192
    && !value.message.includes('\0'), 'SOURCE_METADATA_UNAVAILABLE');
  const lines = [`tree ${root}`, ...value.parent_ids.map(x => `parent ${x}`)];
  for (const [role, key] of [['author', 'authored_date'], ['committer', 'committed_date']]) {
    const date = value[key];
    check(validName(value[`${role}_name`]) && validName(value[`${role}_email`])
      && typeof date === 'string' && /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.000)?[+-]\d{2}:\d{2}$/.test(date),
      'SOURCE_METADATA_UNAVAILABLE');
    const time = Date.parse(date); check(Number.isSafeInteger(time) && time % 1000 === 0, 'SOURCE_METADATA_UNAVAILABLE');
    const offset = date.slice(-6).replace(':', '');
    lines.push(`${role} ${value[`${role}_name`]} <${value[`${role}_email`]}> ${time / 1000} ${offset}`);
  }
  const bytes = Buffer.from(lines.join('\n') + '\n\n' + value.message);
  check(oid('commit', bytes) === expected, 'SOURCE_METADATA_UNAVAILABLE');
  return bytes;
}
function treeObject(rows, expected, component, next, directory, prefix) {
  check(Array.isArray(rows) && rows.length > 0 && rows.length < 100, 'SOURCE_METADATA_UNAVAILABLE');
  const names = new Set();
  const entries = rows.map(x => {
    check(x && typeof x.name === 'string' && /^[A-Za-z0-9_.-]+$/.test(x.name)
      && x.name !== '.' && x.name !== '..' && !names.has(x.name) && isOid(x.id)
      && ['040000', '100644', '100755', '120000', '160000'].includes(x.mode)
      && x.type === (x.mode === '040000' ? 'tree' : x.mode === '160000' ? 'commit' : 'blob')
      && x.path === (prefix ? prefix + '/' : '') + x.name, 'SOURCE_METADATA_UNAVAILABLE');
    names.add(x.name); return x;
  });
  entries.sort((a, b) => Buffer.compare(Buffer.from(a.name + (a.type === 'tree' ? '/' : '')),
    Buffer.from(b.name + (b.type === 'tree' ? '/' : ''))));
  const bytes = Buffer.concat(entries.map(x => Buffer.concat([Buffer.from(`${x.mode === '040000' ? '40000' : x.mode} ${x.name}\0`), Buffer.from(x.id, 'hex')])));
  const selected = entries.find(x => x.name === component);
  check(oid('tree', bytes) === expected && selected?.id === next
    && selected.mode === (directory ? '040000' : '100644') && selected.type === (directory ? 'tree' : 'blob'), 'SOURCE_METADATA_UNAVAILABLE');
  return bytes;
}

function safeRead(root, relative, maximum, budget) {
  check(typeof relative === 'string' && !path.isAbsolute(relative) && relative.split('/').every(x => x && x !== '.' && x !== '..'), 'PUBLIC_DATA_UNAVAILABLE');
  let current = root;
  check(fs.realpathSync(root) === root && fs.lstatSync(root).isDirectory(), 'PUBLIC_DATA_UNAVAILABLE');
  for (const part of relative.split('/')) {
    current = path.join(current, part); check(!fs.lstatSync(current).isSymbolicLink(), 'PUBLIC_DATA_UNAVAILABLE');
  }
  const fd = fs.openSync(current, fs.constants.O_RDONLY | fs.constants.O_NOFOLLOW);
  try {
    const stat = fs.fstatSync(fd);
    check(stat.isFile() && stat.size >= 0 && stat.size <= maximum, 'PUBLIC_DATA_UNAVAILABLE');
    budget.charge('file', stat.size);
    const bytes = fs.readFileSync(fd);
    check(bytes.length === stat.size, 'PUBLIC_DATA_UNAVAILABLE'); return bytes;
  } finally { fs.closeSync(fd); }
}
function addedFile(raw, name, expected) {
  let text;
  try { text = utf8(raw); } catch { fail('PUBLIC_DATA_UNAVAILABLE'); }
  check(!text.includes('\0') && text.endsWith('\n'), 'PUBLIC_DATA_UNAVAILABLE');
  const lines = text.slice(0, -1).split('\n');
  if (lines[0] === `diff --git a/${name} b/${name}`) {
    check(lines.shift() === `diff --git a/${name} b/${name}` && lines.shift() === 'new file mode 100644', 'PUBLIC_DATA_UNAVAILABLE');
    check(/^index 0+\.\.[a-f0-9]+$/.test(lines.shift() || ''), 'PUBLIC_DATA_UNAVAILABLE');
    check(lines.shift() === '--- /dev/null' && lines.shift() === `+++ b/${name}`, 'PUBLIC_DATA_UNAVAILABLE');
  }
  const hunk = /^@@ -0,0 \+1(?:,([0-9]+))? @@$/.exec(lines.shift() || '');
  check(hunk, 'PUBLIC_DATA_UNAVAILABLE');
  const count = hunk[1] === undefined ? 1 : Number(hunk[1]);
  let content = '', actual = 0;
  for (let i = 0; i < lines.length; i++) {
    if (lines[i] === '\\ No newline at end of file') {
      check(i === lines.length - 1 && actual > 0 && content.endsWith('\n'), 'PUBLIC_DATA_UNAVAILABLE'); content = content.slice(0, -1);
    } else {
      check(lines[i].startsWith('+'), 'PUBLIC_DATA_UNAVAILABLE'); content += lines[i].slice(1) + '\n'; actual++;
    }
  }
  const bytes = Buffer.from(content);
  check(actual === count && oid('blob', bytes) === expected, 'PUBLIC_DATA_UNAVAILABLE'); return bytes;
}
function publicData(data, meta, budget) {
  check(Array.isArray(meta.files) && meta.files.length === 55 && meta.file_count === 55
    && new Set(meta.files.map(x => x?.id)).size === 55 && new Set(meta.files.map(x => x?.path)).size === 55, 'PUBLIC_DATA_UNAVAILABLE');
  const result = {};
  for (const [name, expected] of Object.entries(ROOT_PINS)) {
    const file = meta.files.find(x => x.path === name);
    check(file && positive(file.id) && file.old_path === name && file.status === 'new' && file.content_status === 'available'
      && file.truncated === false && /^[a-f0-9]{64}$/.test(file.diff_sha256 || ''), 'PUBLIC_DATA_UNAVAILABLE');
    const safeName = name.replace(/\//g, '-').replace(/[^a-zA-Z0-9._-]/g, '_');
    check(file.diff_file === `diffs/${String(file.id).padStart(6, '0')}-${safeName}.diff`, 'PUBLIC_DATA_UNAVAILABLE');
    const raw = safeRead(data, file.diff_file, 256 * 1024, budget);
    check(raw.length === file.diff_bytes && sha256(raw) === file.diff_sha256, 'PUBLIC_DATA_UNAVAILABLE');
    result[name] = addedFile(raw, name, expected); budget.charge('decoded', result[name].length);
  }
  return result;
}

function octal(bytes) {
  check(/^[0-7]{1,11}[\0 ]*$/.test(bytes.toString('latin1')), 'PACKAGE_MISMATCH');
  return Number.parseInt(bytes.toString('latin1').replace(/\0/g, '').trim(), 8);
}
function singleGzip(bytes, budget) {
  check(bytes.length >= 18 && bytes[0] === 31 && bytes[1] === 139 && bytes[2] === 8 && (bytes[3] & 0xe0) === 0,
    'PACKAGE_MISMATCH');
  const flags = bytes[3]; let start = 10;
  if (flags & 4) {
    check(start + 2 <= bytes.length - 8, 'PACKAGE_MISMATCH');
    const extra = bytes.readUInt16LE(start); start += 2 + extra;
  }
  for (const flag of [8, 16]) {
    if (flags & flag) {
      check(start < bytes.length - 8, 'PACKAGE_MISMATCH');
      const end = bytes.indexOf(0, start); check(end >= start && end < bytes.length - 8, 'PACKAGE_MISMATCH'); start = end + 1;
    }
  }
  if (flags & 2) start += 2;
  check(start <= 1024 && start < bytes.length - 8, 'PACKAGE_MISMATCH');
  let inflated, checked;
  try {
    inflated = zlib.inflateRawSync(bytes.subarray(start), {info: true, maxOutputLength: LIMITS.tar_bytes});
    check(positive(inflated.engine.bytesWritten) && start + inflated.engine.bytesWritten + 8 === bytes.length, 'PACKAGE_MISMATCH');
    // Gunzip checks header/trailer CRC and size; raw inflate locates the first
    // stream end, so an empty second gzip member cannot hide after valid data.
    checked = zlib.gunzipSync(bytes, {maxOutputLength: LIMITS.tar_bytes});
  } catch { fail('PACKAGE_MISMATCH'); }
  budget.charge('expanded', inflated.buffer.length); budget.charge('expanded', checked.length);
  check(inflated.buffer.equals(checked), 'PACKAGE_MISMATCH'); return checked;
}
function archive(bytes, mirrors, budget, expected = {size: 29621, sha256: PACKAGE_SHA, oid: BLOB, tarSize: 136192, count: 29}) {
  check(Buffer.isBuffer(bytes) && bytes.length === expected.size && sha256(bytes) === expected.sha256
    && oid('blob', bytes) === expected.oid, 'PACKAGE_MISMATCH');
  const tar = singleGzip(bytes, budget);
  check(tar.length === expected.tarSize && tar.length <= LIMITS.tar_bytes, 'PACKAGE_MISMATCH');
  const seen = new Set(), members = []; let offset = 0, terminated = false;
  while (offset + 512 <= tar.length) {
    const h = tar.subarray(offset, offset + 512);
    if (h.every(x => x === 0)) {
      check(tar.length - offset === 1024 && tar.subarray(offset).every(x => x === 0), 'PACKAGE_MISMATCH');
      terminated = true; offset = tar.length; break;
    }
    check(h.subarray(257, 263).equals(Buffer.from('ustar\0')) && h.subarray(263, 265).toString('ascii') === '00'
      && h.subarray(345, 500).every(x => x === 0) && h[156] === 48 && octal(h.subarray(100, 108)) === 420,
      'PACKAGE_MISMATCH');
    const end = h.subarray(0, 100).indexOf(0);
    check(end > 0 && h.subarray(end, 100).every(x => x === 0), 'PACKAGE_MISMATCH');
    const name = h.subarray(0, end).toString('ascii');
    check(h.subarray(0, end).every(x => x >= 32 && x <= 126) && /^gitlab-runner\/[A-Za-z0-9_./-]+$/.test(name)
      && name.split('/').every(x => x && x !== '.' && x !== '..') && !seen.has(name), 'PACKAGE_MISMATCH');
    check(octal(h.subarray(148, 156)) === h.reduce((s, x, i) => s + (i >= 148 && i < 156 ? 32 : x), 0), 'PACKAGE_MISMATCH');
    const size = octal(h.subarray(124, 136)), padded = Math.ceil(size / 512) * 512;
    check(offset + 512 + padded <= tar.length, 'PACKAGE_MISMATCH');
    const content = tar.subarray(offset + 512, offset + 512 + size), mirrorName = MIRRORS + name + '.fixture';
    check(Buffer.isBuffer(mirrors[mirrorName]) && content.equals(mirrors[mirrorName])
      && tar.subarray(offset + 512 + size, offset + 512 + padded).every(x => x === 0), 'PACKAGE_MISMATCH');
    seen.add(name); members.push({name, size, mode: '0644', sha256: sha256(content), root_blob_oid: oid('blob', mirrors[mirrorName])});
    check(members.length <= expected.count, 'PACKAGE_MISMATCH'); offset += 512 + padded;
  }
  check(terminated && offset === tar.length && members.length === expected.count
    && Object.keys(mirrors).length === expected.count, 'PACKAGE_MISMATCH'); return members;
}
function decodeCarrier(bytes, budget) {
  let text;
  try { text = utf8(bytes); } catch { fail('PACKAGE_MISMATCH'); }
  check(/^[A-Za-z0-9+/=\n]+$/.test(text) && text.endsWith('\n'), 'PACKAGE_MISMATCH');
  const canonical = text.replace(/\n/g, '');
  const decoded = Buffer.from(canonical, 'base64');
  check(decoded.toString('base64') === canonical && decoded.length === 29621, 'PACKAGE_MISMATCH');
  budget.charge('decoded', decoded.length); return decoded;
}

function prove(meta, data, env, budget, get) {
  budget.phase = 'native_identity';
  const job = authenticate(meta, env, get);
  budget.phase = 'related_anchor';
  const anchor = relatedAnchor(get); // No private source metadata before native identity/binding.
  budget.phase = 'source_commit';
  const commit = commitObject(get(`/projects/419/repository/commits/${COMMIT}`, 'read').value, ROOT, COMMIT);
  budget.charge('metadata', commit.length);
  const trees = [];
  budget.phase = 'source_tree';
  for (const [prefix, expected, component, next] of TREE_CHAIN) {
    const reply = get(treeEndpoint(prefix), 'read'); page(reply.value, reply.headers, 1, 1);
    const raw = treeObject(reply.value, expected, component, next, next !== BLOB, prefix);
    budget.charge('metadata', raw.length); trees.push({oid: expected, size: raw.length, sha256: sha256(raw)});
  }
  budget.phase = 'public_data';
  const root = publicData(data, meta, budget);
  budget.phase = 'decode_carrier';
  const compressed = decodeCarrier(root[CARRIER], budget);
  delete root[CARRIER];
  budget.phase = 'verify_archive';
  const members = archive(compressed, root, budget);
  budget.phase = 'closing_identity';
  checkJob(get('/job', 'job').value, env, job); checkMr(get('/projects/1055/merge_requests/424', 'read').value);
  budget.charge('finish');
  budget.phase = 'complete';
  return {status: 'ok', capability: CAPABILITY, coverage: 'archive_source_correspondence_only',
    root_execution: {project_id: 1055, mr_iid: 424, job_id: job.id, pipeline_id: job.pipeline.id, base_sha: BASE, head_sha: HEAD},
    native_anchor: anchor, commit: {oid: COMMIT, tree: ROOT, size: commit.length, sha256: sha256(commit)}, trees,
    compressed: {size: compressed.length, sha256: sha256(compressed), git_blob_oid: oid('blob', compressed)}, members,
    private_419_body_requests: 0, candidate_code_executed: false, formal_review_pass: false, runtime_verified: false,
    not_covered: ['other_13_plain_fixtures', 'upstream_publisher_identity', 'helm_render', 'deployment', 'business_acceptance']};
}

function main() {
  const budget = new Budget(); let result;
  try {
    const env = process.env;
    check(process.argv.length === 2 && /^[a-f0-9]{40}$/.test(env.NACOS_WITNESS_SKILLS_SHA || '')
      && /^[a-f0-9]{64}$/.test(env.NACOS_WITNESS_HELPER_SHA || ''), 'INSTALLATION_UNAVAILABLE');
    const helper = fs.readFileSync(__filename); budget.charge('implementation', helper.length);
    check(sha256(helper) === env.NACOS_WITNESS_HELPER_SHA, 'INSTALLATION_UNAVAILABLE');
    check(typeof env.CI_PROJECT_DIR === 'string' && path.isAbsolute(env.CI_PROJECT_DIR)
      && fs.realpathSync(env.CI_PROJECT_DIR) === env.CI_PROJECT_DIR, 'INSTALLATION_UNAVAILABLE');
    const data = path.join(env.CI_PROJECT_DIR, '.code-review/work/review-data');
    check(env.REVIEW_DATA_DIR === data, 'INSTALLATION_UNAVAILABLE');
    budget.phase = 'read_meta';
    const meta = JSON.parse(utf8(safeRead(data, 'meta.json', 256 * 1024, budget)));
    result = prove(meta, data, env, budget, (endpoint, auth) => nativeGet(endpoint, auth, env, budget));
    result.producer = {skills_sha: env.NACOS_WITNESS_SKILLS_SHA, helper_sha256: sha256(helper)};
  } catch (error) {
    let reason = 'WITNESS_UNAVAILABLE';
    try { const candidate = error?.reason; if (REASONS.has(candidate)) reason = candidate; } catch { /* Unknown stays closed. */ }
    result = {status: 'unknown', capability: CAPABILITY,
      reason,
      diagnostic: diagnostic(budget.phase, error)};
  }
  result.budget = budget.receipt();
  let output = JSON.stringify(result);
  if (Buffer.byteLength(output) > LIMITS.output_bytes) output = JSON.stringify({status: 'unknown', capability: CAPABILITY,
    reason: 'BUDGET_EXCEEDED', diagnostic: diagnostic(budget.phase), budget: budget.receipt()});
  process.stdout.write(output + '\n');
}
if (require.main === module) main();
module.exports = {Budget, LIMITS, HEAD, BASE, COMMIT, ROOT, BLOB, ROOT_PINS, TREE_CHAIN, CARRIER, MIRRORS,
  sha256, oid, headers, page, nativeGet, authenticate, relatedAnchor, commitObject, treeObject,
  safeRead, addedFile, publicData, singleGzip, archive, decodeCarrier, prove};

'use strict';

// Called after runtime attestation, before the review agent starts. No network.
const fs = require('node:fs');
const path = require('node:path');
const crypto = require('node:crypto');
const HEAD = '8536a38701471f7cce92ca941a85625c43503b95';
const ARCHIVE_HELPER_SHA = 'ceb1789d4139db0b3f19ed8c16adb34794aa768c8c2e41a278245dce0ff7a4ad';
const ARCHIVE_TEMPLATE_SHA = 'acda2e0aad983af77fd10aea6e59ef3d168f454491463c38fbb522ea1bd21059';
const hash = bytes => crypto.createHash('sha256').update(bytes).digest('hex');
const check = condition => { if (!condition) throw new Error('WITNESS_INSTALLATION_UNAVAILABLE'); };

function regular(file, maximum) {
  check(!fs.lstatSync(file).isSymbolicLink() && fs.realpathSync(file) === file);
  const fd = fs.openSync(file, fs.constants.O_RDONLY | fs.constants.O_NOFOLLOW);
  try {
    const s = fs.fstatSync(fd); check(s.isFile() && s.size <= maximum && (s.mode & 0o022) === 0);
    const value = fs.readFileSync(fd); check(value.length === s.size); return value;
  } finally { fs.closeSync(fd); }
}
function install(env = process.env) {
  if (env.CI_PROJECT_ID !== '1055' || env.CI_PROJECT_PATH !== 'engineering/ci-templates'
      || env.CI_MERGE_REQUEST_IID !== '424' || env.CI_COMMIT_SHA !== HEAD
      || env.CI_PIPELINE_SOURCE !== 'merge_request_event' || env.CI_MERGE_REQUEST_EVENT_TYPE !== 'detached') return false;
  check(path.isAbsolute(env.CI_PROJECT_DIR || '') && fs.realpathSync(env.CI_PROJECT_DIR) === env.CI_PROJECT_DIR);
  const work = path.join(env.CI_PROJECT_DIR, '.code-review/work');
  const source = path.join(work, 'home/.opencode/skills/quality/code-review/scripts');
  const tools = path.join(work, 'home/.config/opencode/tools');
  check(env.CODE_REVIEW_WORKSPACE === work && env.XDG_CONFIG_HOME === path.dirname(path.dirname(tools))
    && fs.realpathSync(source) === source && path.dirname(__filename) === source);
  const helper = path.join(source, 'nacos_archive_witness.cjs');
  const helperHash = hash(regular(helper, 65536));
  // This comparison precedes every helper require, including LIMITS loading.
  check(helperHash === ARCHIVE_HELPER_SHA);
  const skillsSha = regular(path.join(work, 'skills.sha'), 41).toString('ascii').trim();
  check(/^[a-f0-9]{40}$/.test(skillsSha));
  const limits = require('./nacos_archive_witness.cjs').LIMITS;
  const specifications = [
    ['nacos-archive-witness/v1', 'nacos_archive_witness.cjs', 'verify_nacos_runner_archive.ts'],
    ['nacos-plain-source-witness/v1', 'nacos_plain_source_witness.cjs', 'verify_nacos_runner_plain_source.ts']
  ];
  // Validate both inputs before creating either tool. The new helper is never
  // executed by installation; each caller independently pins its own bytes.
  const rendered = specifications.map(([capability, helperName, caller]) => {
    const file = path.join(source, helperName);
    const digest = hash(regular(file, 65536));
    const bytes = regular(path.join(source, caller), 8192);
    if (caller === 'verify_nacos_runner_archive.ts') check(hash(bytes) === ARCHIVE_TEMPLATE_SHA);
    let template = bytes.toString('utf8');
    for (const [key, value] of Object.entries({HELPER: file, NODE: process.execPath, HELPER_SHA: digest, SKILLS_SHA: skillsSha, LIMITS: limits})) {
      const marker = `__WITNESS_${key}_JSON__`; check(template.split(marker).length === 2);
      template = template.replace(marker, JSON.stringify(value));
    }
    check(!template.includes('__WITNESS_') && Buffer.byteLength(template) <= 16384);
    return {capability, helperHash: digest, caller, template};
  });
  fs.mkdirSync(tools, {recursive: true, mode: 0o700}); check(fs.realpathSync(tools) === tools);
  for (const {caller} of rendered) {
    const target = path.join(tools, caller);
    if (fs.existsSync(target)) check(!fs.lstatSync(target).isSymbolicLink() && fs.lstatSync(target).isFile());
  }
  for (const {caller, template} of rendered) {
    const target = path.join(tools, caller);
    const temporary = target + `.${process.pid}.tmp`;
    const fd = fs.openSync(temporary, fs.constants.O_WRONLY | fs.constants.O_CREAT | fs.constants.O_EXCL, 0o600);
    try { fs.writeFileSync(fd, template); fs.fchmodSync(fd, 0o444); } finally { fs.closeSync(fd); }
    fs.renameSync(temporary, target);
    check(hash(regular(target, 16384)) === hash(Buffer.from(template)));
  }
  for (const {capability, helperHash: digest, template} of rendered) {
    process.stdout.write(`[code-review] installed ${capability} skills=${skillsSha} helper_sha256=${digest} caller_sha256=${hash(Buffer.from(template))}\n`);
  }
  return true;
}
if (require.main === module) {
  try { check(process.argv.length === 2); install(); }
  catch { process.stderr.write('WITNESS_INSTALLATION_UNAVAILABLE\n'); process.exitCode = 1; }
}
module.exports = {install};

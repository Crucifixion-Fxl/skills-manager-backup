'use strict';

const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const { execFileSync, spawnSync } = require('node:child_process');
const { runLocal } = require('../cli/src/local-tdd');
const { checkLocalEvidence } = require('../cli/src/local-evidence-check');

function fixture(t, beforeCommit = () => {}) {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), 'tracking-candidate-'));
  t.after(() => fs.rmSync(root, { recursive: true, force: true }));
  // GitLab exports GIT variables in some runners. Keep this isolated fixture in its own repository.
  const isolatedEnv = Object.fromEntries(Object.entries(process.env).filter(([key]) => !key.startsWith('GIT_')));
  const git = (...args) => execFileSync('git', args, { cwd: root, env: isolatedEnv, encoding: 'utf8' }).trim();
  const example = path.resolve(__dirname, '../examples/local-tdd');
  for (const entry of ['local.yaml', 'baseline.yaml', 'changes', 'scenarios', 'src', 'driver.js']) {
    fs.cpSync(path.join(example, entry), path.join(root, entry), { recursive: true });
  }
  beforeCommit(root);
  git('init', '-q');
  git('config', 'user.name', 'Tracking Fixture');
  git('config', 'user.email', 'tracking-fixture@example.invalid');
  git('config', 'commit.gpgsign', 'false');
  git('add', '.');
  git('commit', '-qm', 'Original fixture');
  const diffBase = git('rev-parse', 'HEAD');
  const config = path.join(root, 'local.yaml');
  const env = { ...isolatedEnv, GITLAB_CI: 'true', CI_PIPELINE_SOURCE: 'merge_request_event',
    CI_COMMIT_SHA: diffBase, CI_MERGE_REQUEST_EVENT_TYPE: 'detached', CI_MERGE_REQUEST_DIFF_BASE_SHA: diffBase,
    CI_MERGE_REQUEST_IID: '1', CI_PROJECT_ID: '2', CI_PIPELINE_ID: '3', CI_JOB_ID: '4',
    CI_JOB_URL: 'https://gitlab.example.invalid/project/-/jobs/4' };

  const commit = message => {
    git('add', '-u');
    git('commit', '-qm', message);
    env.CI_COMMIT_SHA = git('rev-parse', 'HEAD');
  };
  return { root, config, git, env, diffBase, commit };
}

test('candidate CI rejects missing provenance, a replayed job and a report from the previous code', async t => {
  const { root, config, git, env, diffBase } = fixture(t);
  const local = await runLocal(config, env);
  assert.throws(() => checkLocalEvidence(config, local.evidencePath, { ci: true, env }), { code: 'EVIDENCE_CANDIDATE' });
  const original = await runLocal(config, env, { ci: true, evidenceDir: 'candidate' });
  assert.equal(original.status, 'PASS');
  assert.equal(checkLocalEvidence(config, original.evidencePath, { ci: true, env }).ci.commit, diffBase);
  assert.throws(() => checkLocalEvidence(config, original.evidencePath, { ci: true,
    env: { ...env, CI_JOB_ID: '5', CI_JOB_URL: 'https://gitlab.example.invalid/project/-/jobs/5' } }), { code: 'EVIDENCE_CANDIDATE' });

  const source = path.join(root, 'src/session.js');
  fs.writeFileSync(source, fs.readFileSync(source, 'utf8').replace('visible_elapsed_ms: this.clock() - this.startedAt',
    'visible_elapsed_ms: Math.floor((this.clock() - this.startedAt) / 1000)'));
  await assert.rejects(runLocal(config, env, { ci: true }), { code: 'CI_CHECKOUT' });
  git('add', 'src/session.js');
  git('commit', '-qm', 'Change milliseconds to seconds');
  env.CI_COMMIT_SHA = git('rev-parse', 'HEAD');
  assert.notEqual(env.CI_COMMIT_SHA, diffBase);
  assert.equal(checkLocalEvidence(config, original.evidencePath).status, 'PASS');
  assert.throws(() => checkLocalEvidence(config, original.evidencePath, { ci: true, env }), { code: 'EVIDENCE_CANDIDATE' });
  const broken = await runLocal(config, env, { ci: true, evidenceDir: 'candidate' });
  assert.equal(broken.status, 'FAIL');
  assert.equal(broken.groups.new.status, 'PASS');
  assert.equal(broken.groups.regression.status, 'FAIL');
  const leave = broken.scenarios.find(item => item.id === 'regression-leave');
  assert.equal(leave.error.code, 'FIELD_MISMATCH');
  assert.equal(leave.capture.events[0].fields.visible_elapsed_ms, 0);
});

const impactPolicy = 'tracking.impact.yaml';
function impactFixture(t) {
  return fixture(t, root => {
    fs.mkdirSync(path.join(root, 'docs'));
    fs.mkdirSync(path.join(root, 'ios'));
    fs.writeFileSync(path.join(root, 'docs/guide.md'), 'Original docs\n');
    fs.writeFileSync(path.join(root, 'ios/host.js'), 'Original host adapter\n');
    const config = path.join(root, 'local.yaml');
    fs.appendFileSync(config, `  - id: ios-leave
    purpose: regression
    platform: ios
    scenario: scenarios/regression-leave.yaml
    argv: [node, driver.js]
`);
    const driver = path.join(root, 'driver.js');
    fs.writeFileSync(driver, fs.readFileSync(driver, 'utf8')
      .replace("const id = process.env.TRACKING_SCENARIO_ID;", "const id = process.env.TRACKING_SCENARIO_ID.replace('ios-leave', 'regression-leave');"));
    fs.writeFileSync(path.join(root, impactPolicy), `schemaVersion: 1
kind: localTrackingImpact
ignore: [docs/]
fallback:
  - {id: new-ready, platform: node}
  - {id: regression-leave, platform: node}
  - {id: ios-leave, platform: ios}
rules:
  - paths: [src/]
    scenarios: [{id: regression-leave, platform: node}, {id: ios-leave, platform: ios}]
  - paths: [ios/]
    scenarios: [{id: ios-leave, platform: ios}]
`);
  });
}

const runOptions = { ci: true, impactPolicy, evidenceDir: 'candidate' };
const cli = path.resolve(__dirname, '../cli/bin/events-tdd.js');
function invoke(command, fixture, options) {
  const result = spawnSync(process.execPath, [cli, command, `--config=${fixture.config}`, '--ci=gitlab',
    `--impact=${impactPolicy}`, ...options], { env: fixture.env, cwd: fixture.root, encoding: 'utf8', timeout: 15000 });
  return { ...result, output: result.stdout ? JSON.parse(result.stdout) : undefined };
}

test('CI impact uses the Git diff, requires both shared-code scenarios and verifies the recorded scope', async t => {
  const project = impactFixture(t);
  const { root, config, env, commit } = project;
  fs.appendFileSync(path.join(root, 'src/session.js'), '\n// Shared behavior changed\n');
  commit('Change shared behavior');
  const run = invoke('run-local', project, ['--evidence-dir=candidate']);
  assert.equal(run.status, 0, run.stderr);
  assert.equal(run.output.status, 'PASS');
  assert.deepEqual(run.output.impact.required, [
    { id: 'regression-leave', platform: 'node' }, { id: 'ios-leave', platform: 'ios' }
  ]);
  assert.deepEqual(run.output.impact.paths, ['src/session.js']);
  assert.equal(run.output.scenarios.length, 4);
  const check = invoke('check-local-evidence', project, [`--evidence=${run.output.evidencePath}`]);
  assert.equal(check.status, 0, check.stderr);
  assert.deepEqual(check.output.impact, run.output.impact);
  assert.throws(() => checkLocalEvidence(config, run.output.evidencePath, { ci: true, env }), { code: 'EVIDENCE_IMPACT' });
});

test('CI impact rejects a shared change with an omitted platform even if the candidate edits the policy', t => {
  const project = impactFixture(t);
  const { root, config, commit } = project;
  fs.appendFileSync(path.join(root, 'src/session.js'), '\n// Shared behavior changed\n');
  fs.writeFileSync(config, fs.readFileSync(config, 'utf8').replace(/  - id: ios-leave\n[\s\S]+$/, ''));
  // A candidate may edit policy and config together. Only the comparison tree supplies the policy.
  const policy = path.join(root, impactPolicy);
  fs.writeFileSync(policy, fs.readFileSync(policy, 'utf8')
    .replace(/  - \{id: ios-leave, platform: ios\}\n/, '')
    .replace(', {id: ios-leave, platform: ios}', '')
    .replace(/  - paths: \[ios\/\]\n[\s\S]+$/, ''));
  commit('Drop iOS execution and change the candidate policy');
  const incomplete = invoke('run-local', project, ['--evidence-dir=candidate']);
  assert.equal(incomplete.status, 1);
  assert.match(incomplete.stderr, /IMPACT_COVERAGE.*ios-leave\/ios/);
});

test('CI impact independently accepts docs-only SKIP and runs fallback on unclassified paths', async t => {
  const { root, config, env, git, commit } = impactFixture(t);
  fs.appendFileSync(path.join(root, 'docs/guide.md'), '\nDocumentation edit\n');
  commit('Edit docs');
  const skipped = await runLocal(config, env, runOptions);
  assert.equal(skipped.status, 'SKIP');
  assert.equal(skipped.scenarios.length, 0);
  assert.deepEqual(skipped.impact.paths, ['docs/guide.md']);
  assert.equal(checkLocalEvidence(config, skipped.evidencePath, { ...runOptions, env }).status, 'SKIP');
  assert.throws(() => checkLocalEvidence(config, skipped.evidencePath), { code: 'EVIDENCE_NOT_PASS' });

  git('mv', 'ios/host.js', 'docs/adapter.js');
  const fallback = path.join(root, 'dependencies.lock');
  fs.writeFileSync(fallback, '1\n');
  git('add', 'dependencies.lock');
  commit('Move host adapter and change an unclassified dependency');
  const run = await runLocal(config, env, runOptions);
  assert.equal(run.status, 'PASS');
  assert.equal(run.impact.usedFallback, true);
  assert.ok(run.impact.paths.includes('ios/host.js'));
  assert.equal(run.impact.required.length, 3);
});

test('CI impact compares a merged result to its actual target', async t => {
  const { root, config, env, commit } = impactFixture(t);
  fs.appendFileSync(path.join(root, 'src/session.js'), '\n// A target-only change\n');
  commit('Target moves independently');
  env.CI_MERGE_REQUEST_TARGET_BRANCH_SHA = env.CI_COMMIT_SHA;
  env.CI_MERGE_REQUEST_EVENT_TYPE = 'merged_result';
  fs.appendFileSync(path.join(root, 'docs/guide.md'), '\nOnly this edit is in the merge result\n');
  commit('Simulated merge result');
  const result = await runLocal(config, env, runOptions);
  assert.equal(result.status, 'SKIP');
  assert.equal(result.impact.base, env.CI_MERGE_REQUEST_TARGET_BRANCH_SHA);
  assert.deepEqual(result.impact.paths, ['docs/guide.md']);
  assert.equal(checkLocalEvidence(config, result.evidencePath, { ...runOptions, env }).status, 'SKIP');
});

test('CI refuses an untracked scenario even when checkout and declared behavior match', async t => {
  const { root, config, env, git } = impactFixture(t);
  const scenario = path.join(root, 'scenarios/regression-leave.yaml');
  git('rm', '--cached', 'scenarios/regression-leave.yaml');
  git('commit', '-qm', 'Remove scenario from Git while leaving it on disk');
  env.CI_COMMIT_SHA = git('rev-parse', 'HEAD');
  assert.ok(fs.existsSync(scenario));
  await assert.rejects(runLocal(config, env, runOptions), { code: 'CI_INPUT_UNTRACKED' });
});

'use strict';
const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const { spawnSync } = require('node:child_process');
const YAML = require('yaml');
const cli = path.resolve(__dirname, '../cli/bin/events-tdd.js');
const event = name => ({ type: 'SELF_DEFINE', trackerType: 'BASE', spm: [name], eventName: name, point: name,
  parameters: [{ name: 'elapsed_ms', valueType: 'integer', isRequired: true }] });
function fixture(t) {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'tracking-local-'));
  t.after(() => fs.rmSync(dir, { recursive: true, force: true }));
  const old = event('old_play'), added = event('new_play');
  const { digest } = require('../cli/src/contracts');
  const baseline = { schemaVersion: 1, kind: 'baseline', host: 'lab', application: 'lab', applicationId: 1,
    release: { id: 1, version: '1-0-0', status: 3 }, events: [old] };
  const change = { schemaVersion: 1, kind: 'change', issue: '182', host: 'lab', applicationId: 1,
    baseDigest: digest(baseline.events), operations: [{ event: added, field: '$event', before: { exists: false }, after: added }] };
  const config = { schemaVersion: 1, kind: 'localTdd', version: '1-0-1', baseline: 'baseline.yaml', changes: ['change.yaml'],
    evidenceDir: 'docs/tracking', report: 'issue-182', scenarios: [
      { id: 'new', purpose: 'new', platform: 'node', scenario: 'new.yaml', argv: [process.execPath, 'driver.js', 'new_play'],
        contexts: [{ schema: 'iglu:com.base/context/jsonschema/1-0-0', fields: { environment: 'test' } }] },
      { id: 'old', purpose: 'regression', platform: 'node', scenario: 'old.yaml', argv: [process.execPath, 'driver.js', 'old_play'],
        contexts: [{ schema: 'iglu:com.base/context/jsonschema/1-0-0', fields: { environment: 'test' } }] }
    ] };
  const scenario = event => ({ schemaVersion: 1, kind: 'scenario', host: 'lab', applicationId: 1,
    expectations: [{ event, count: 1, fields: { elapsed_ms: 120 } }] });
  for (const [file, value] of Object.entries({ 'baseline.yaml': baseline, 'change.yaml': change, 'config.yaml': config,
    'new.yaml': scenario(added), 'old.yaml': scenario(old) })) fs.writeFileSync(path.join(dir, file), YAML.stringify(value));
  fs.writeFileSync(path.join(dir, 'driver.js'), `const fs=require('node:fs');
const name=process.argv[2];
const row={type:'SELF_DEFINE',trackerType:'BASE',spm:[name],eventName:name,
 schemaVersion:process.env.TRACKING_SCHEMA_VERSION,
 schemaUri:'iglu:com.lab/'+name+'/jsonschema/'+process.env.TRACKING_SCHEMA_VERSION,
 fields:{elapsed_ms:120},contexts:[{schema:'iglu:com.base/context/jsonschema/1-0-0',data:{environment:'test'}}]};
fs.writeFileSync(process.env.TRACKING_CAPTURE_PATH, JSON.stringify({events:[row]}));`);
  return { dir, config, write: () => fs.writeFileSync(path.join(dir, 'config.yaml'), YAML.stringify(config)) };
}
function run(dir) {
  const child = spawnSync(process.execPath, [cli, 'run-local', `--config=${path.join(dir, 'config.yaml')}`], { encoding: 'utf8', timeout: 15000 });
  const json = path.join(dir, 'docs/tracking/1-0-1/issue-182.json');
  return { ...child, report: fs.existsSync(json) ? JSON.parse(fs.readFileSync(json)) : null };
}
test('L2-LOCAL-001 CLI executes new and historical scenarios, writes versioned HTML without commit', t => {
  const { dir } = fixture(t); const result = run(dir);
  assert.equal(result.status, 0, result.stderr);
  assert.equal(result.report.status, 'PASS');
  assert.equal(result.report.groups.new.status, 'PASS');
  assert.equal(result.report.groups.regression.status, 'PASS');
  assert.equal(result.report.scenarios.length, 2);
  assert.equal(result.report.platformStatus, 'NOT_RUN');
  const html = fs.readFileSync(path.join(dir, 'docs/tracking/1-0-1/issue-182.html'), 'utf8');
  assert.match(html, /历史埋点回归/); assert.match(html, /新增埋点/);
  assert.equal('commit' in result.report, false);
});
test('L2-LOCAL-002 new event passes but changed historical parameter fails the whole run', t => {
  const { dir } = fixture(t);
  fs.appendFileSync(path.join(dir, 'driver.js'), `\nif(name==='old_play'){row.fields.elapsed_ms='120';fs.writeFileSync(process.env.TRACKING_CAPTURE_PATH,JSON.stringify({events:[row]}));}`);
  const result = run(dir);
  assert.equal(result.status, 1); assert.equal(result.report.status, 'FAIL');
  assert.equal(result.report.groups.new.status, 'PASS');
  assert.equal(result.report.groups.regression.status, 'FAIL');
  assert.equal(result.report.scenarios[1].capture.events[0].fields.elapsed_ms, '120');
});
test('L2-LOCAL-003 a prior successful capture cannot hide a driver which writes nothing', t => {
  const { dir, config, write } = fixture(t); assert.equal(run(dir).status, 0);
  config.scenarios[1].argv = [process.execPath, '-e', '']; write();
  const result = run(dir); assert.equal(result.status, 1);
  assert.equal(result.report.scenarios[1].error.code, 'CAPTURE_MISSING');
});
test('L2-LOCAL-004 timeout produces evidence and does not skip later scenarios', t => {
  const { dir, config, write } = fixture(t);
  config.scenarios[0].argv = [process.execPath, '-e', 'setInterval(()=>{},1000)']; config.scenarios[0].timeoutMs = 80; write();
  const result = run(dir); assert.equal(result.status, 1);
  assert.equal(result.report.scenarios[0].error.code, 'DRIVER_TIMEOUT');
  assert.equal(result.report.scenarios[1].status, 'PASS');
});
test('L2-LOCAL-005 wrong schema version and missing context fail', t => {
  const { dir } = fixture(t);
  fs.appendFileSync(path.join(dir, 'driver.js'), `\nif(name==='new_play'){row.schemaUri='iglu:com.lab/new_play/jsonschema/9-0-0'}else{row.contexts=[]};fs.writeFileSync(process.env.TRACKING_CAPTURE_PATH,JSON.stringify({events:[row]}));`);
  const result = run(dir); assert.equal(result.status, 1);
  assert.deepEqual(result.report.scenarios.map(s => s.error.code), ['SCHEMA_URI','CONTEXT_MISSING']);
});
test('L2-LOCAL-006 regression coverage cannot silently disappear', t => {
  const { dir, config, write } = fixture(t); config.scenarios.pop(); write();
  const result = run(dir); assert.equal(result.status, 1);
  assert.match(result.stderr, /REGRESSION_COVERAGE/);
});
test('L2-LOCAL-007 driver failure preserves partial capture and stderr', t => {
  const { dir } = fixture(t);
  fs.appendFileSync(path.join(dir, 'driver.js'), `\nconsole.error('send failed');process.exitCode=2;`);
  const result = run(dir); assert.equal(result.status, 1);
  assert.equal(result.report.scenarios[0].capture.events.length, 1);
  assert.match(result.report.scenarios[0].stderr, /send failed/);
  assert.equal(result.report.scenarios[0].error.code, 'DRIVER_FAILED');
});

test('L2-LOCAL-008 CI evidence check reads HTML and rechecks capture, not just PASS flags', t => {
  const { dir } = fixture(t); assert.equal(run(dir).status, 0);
  const evidence = path.join(dir, 'docs/tracking/1-0-1/issue-182.html');
  const check = () => spawnSync(process.execPath, [cli, 'check-local-evidence', `--config=${path.join(dir, 'config.yaml')}`,
    `--evidence=${evidence}`], { encoding: 'utf8' });
  assert.equal(check().status, 0);
  fs.writeFileSync(evidence, fs.readFileSync(evidence, 'utf8').replace(/"elapsed_ms":120/g, '"elapsed_ms":"120"'));
  const result = check(); assert.equal(result.status, 1); assert.match(result.stderr, /FIELD_MISMATCH|FIELD_TYPE/);
});
test('L2-LOCAL-009 declared no-change evidence is not accepted for a tracking change', t => {
  const { dir } = fixture(t);
  const child = spawnSync(process.execPath, [cli, 'run-local', `--config=${path.join(dir, 'config.yaml')}`,
    '--no-changes=only documentation changed'], { encoding: 'utf8' });
  assert.equal(child.status, 0, child.stderr);
  const evidence = path.join(dir, 'docs/tracking/1-0-1/issue-182.html');
  const check = spawnSync(process.execPath, [cli, 'check-local-evidence', `--config=${path.join(dir, 'config.yaml')}`,
    `--evidence=${evidence}`], { encoding: 'utf8' });
  assert.equal(check.status, 1); assert.match(check.stderr, /EVIDENCE_NOT_PASS/);
});
test('L2-LOCAL-010 explicit zero-event scenario is supported alongside positive coverage', t => {
  const { dir, config, write } = fixture(t);
  const zero = YAML.parse(fs.readFileSync(path.join(dir, 'new.yaml'), 'utf8'));
  zero.expectations[0].count = 0;
  fs.writeFileSync(path.join(dir, 'zero.yaml'), YAML.stringify(zero));
  config.scenarios.push({ id: 'no-action', purpose: 'new', platform: 'node', scenario: 'zero.yaml',
    argv: [process.execPath, '-e', "require('fs').writeFileSync(process.env.TRACKING_CAPTURE_PATH,JSON.stringify({events:[]}))"] });
  write(); const result = run(dir); assert.equal(result.status, 0, result.stderr);
  assert.equal(result.report.scenarios[2].result.eventCount, 0);
});
test('L2-LOCAL-011 configuration failure replaces a previous passing report', t => {
  const { dir, config, write } = fixture(t); assert.equal(run(dir).status, 0);
  config.scenarios.pop(); write(); const result = run(dir);
  assert.equal(result.status, 1); assert.equal(result.report.status, 'FAIL');
  assert.equal(result.report.error.code, 'REGRESSION_COVERAGE');
});
test('L2-LOCAL-012 valid field types cannot hide a changed historical value or unit', t => {
  const { dir } = fixture(t);
  fs.appendFileSync(path.join(dir, 'driver.js'), `\nif(name==='old_play'){row.fields.elapsed_ms=0;fs.writeFileSync(process.env.TRACKING_CAPTURE_PATH,JSON.stringify({events:[row]}));}`);
  const result = run(dir);
  assert.equal(result.status, 1);
  assert.equal(result.report.groups.new.status, 'PASS');
  assert.equal(result.report.groups.regression.status, 'FAIL');
  assert.equal(result.report.scenarios[1].error.code, 'FIELD_MISMATCH');
});
test('L2-LOCAL-013 shared Context parameter changes are checked for both groups', t => {
  const { dir } = fixture(t);
  fs.appendFileSync(path.join(dir, 'driver.js'), `\nrow.contexts[0].data.environment='wrong-default';fs.writeFileSync(process.env.TRACKING_CAPTURE_PATH,JSON.stringify({events:[row]}));`);
  const result = run(dir);
  assert.equal(result.status, 1);
  assert.equal(result.report.groups.new.status, 'FAIL');
  assert.equal(result.report.groups.regression.status, 'FAIL');
  assert.deepEqual(result.report.scenarios.map(s => s.error.code), ['CONTEXT_FIELD', 'CONTEXT_FIELD']);
});

test('L2-LOCAL-014 timeout kills a SIGTERM-resistant group member after the driver closes',
  { skip: process.platform === 'win32' }, async t => {
    const { dir, config, write } = fixture(t);
    const delay = ms => new Promise(resolve => setTimeout(resolve, ms));
    const pid = name => fs.existsSync(path.join(dir, name)) ? Number(fs.readFileSync(path.join(dir, name), 'utf8')) : null;
    const running = id => {
      if (!id) return false;
      try {
        process.kill(id, 0);
        // An orphan may briefly remain a zombie until the container's init reaps it.
        if (process.platform === 'linux') {
          const stat = fs.readFileSync(`/proc/${id}/stat`, 'utf8');
          return stat.slice(stat.lastIndexOf(')') + 2).split(' ')[0] !== 'Z';
        }
        return true;
      } catch (error) { if (error.code === 'ESRCH' || error.code === 'ENOENT') return false; throw error; }
    };
    fs.writeFileSync(path.join(dir, 'timeout-worker.js'), `const fs = require('node:fs');
process.on('SIGTERM', () => fs.writeFileSync('worker-sigterm', 'received'));
fs.writeFileSync('worker.pid', String(process.pid));
setInterval(() => fs.appendFileSync('worker-ticks', '.'), 20);`);
    fs.writeFileSync(path.join(dir, 'timeout-driver.js'), `const fs = require('node:fs');
fs.writeFileSync('leader.pid', String(process.pid));
require('node:child_process').spawn(process.execPath, ['timeout-worker.js'], { stdio: 'ignore' });
setInterval(() => {}, 1000);`);
    config.scenarios[0].argv = [process.execPath, 'timeout-driver.js'];
    config.scenarios[0].timeoutMs = 1000; write();
    try {
      const result = run(dir);
      assert.equal(result.status, 1, result.stderr);
      assert.equal(result.report.scenarios[0].error.code, 'DRIVER_TIMEOUT');
      assert.equal(result.report.scenarios[1].status, 'PASS');
      assert.ok(pid('worker.pid'), 'the worker must start before the timeout');
      assert.ok(fs.existsSync(path.join(dir, 'worker-sigterm')), 'the worker must receive and ignore SIGTERM');
      assert.equal(running(pid('leader.pid')), false, 'the group leader must already have exited');
      const before = fs.statSync(path.join(dir, 'worker-ticks')).size;
      await delay(150);
      const continuedWriting = fs.statSync(path.join(dir, 'worker-ticks')).size > before;
      t.diagnostic(JSON.stringify({ leaderExited: !running(pid('leader.pid')), receivedSigterm: true,
        continuedWriting, workerRunning: running(pid('worker.pid')), secondScenario: result.report.scenarios[1].status }));
      assert.equal(continuedWriting, false, 'the timed-out process group kept writing after run-local returned');
      assert.equal(running(pid('worker.pid')), false, 'the timed-out worker must be terminated');
    } finally {
      const leader = pid('leader.pid'), worker = pid('worker.pid');
      if (leader) {
        try { process.kill(-leader, 'SIGKILL'); } catch (error) { if (error.code !== 'ESRCH') throw error; }
      }
      for (let attempts = 0; running(worker) && attempts < 100; attempts++) await delay(20);
      t.diagnostic(JSON.stringify({ cleanupComplete: !running(worker) && !running(leader) }));
      assert.equal(running(worker) || running(leader), false, 'test processes must be cleaned up');
    }
  });

test('L2-LOCAL-015 spawn errors preserve DRIVER_FAILED and continue later scenarios', t => {
  const { dir, config, write } = fixture(t);
  config.scenarios[0].argv = [path.join(dir, 'missing-driver')]; write();
  const result = run(dir);
  assert.equal(result.status, 1, result.stderr);
  assert.equal(result.report.scenarios[0].error.code, 'DRIVER_FAILED');
  assert.equal(result.report.scenarios[1].status, 'PASS');
});

test('L2-LOCAL-016 unsupported Windows host starts no driver and invalidates prior PASS', async t => {
  const { dir } = fixture(t);
  assert.equal(run(dir).report.status, 'PASS');
  const source = path.resolve(__dirname, '../cli/src/local-tdd.js');
  const sourceRequire = require('node:module').createRequire(source);
  let spawnCalls = 0;
  const loaded = { exports: {} };
  require('node:vm').runInNewContext(fs.readFileSync(source, 'utf8'), {
    module: loaded, setTimeout, clearTimeout,
    process: { platform: 'win32', env: process.env },
    require: name => name === 'node:child_process' ? { spawn: () => {
      spawnCalls++;
      throw new Error('An unsupported host must not execute a driver');
    } } : sourceRequire(name)
  }, { filename: source });
  await assert.rejects(loaded.exports.runLocal(path.join(dir, 'config.yaml')),
    { code: 'UNSUPPORTED_HOST_PLATFORM' });
  assert.equal(spawnCalls, 0);
  const report = JSON.parse(fs.readFileSync(path.join(dir, 'docs/tracking/1-0-1/issue-182.json'), 'utf8'));
  assert.equal(report.status, 'FAIL');
  assert.equal(report.error.code, 'UNSUPPORTED_HOST_PLATFORM');
  assert.deepEqual(report.scenarios, []);
});

test('L2-LOCAL-017 evidence checker rejects absolute and escaping contract references', t => {
  const { dir, config, write } = fixture(t);
  assert.equal(run(dir).status, 0);
  const evidence = path.join(dir, 'docs/tracking/1-0-1/issue-182.html');
  const { checkLocalEvidence } = require('../cli/src/local-evidence-check');
  const outside = fs.mkdtempSync(path.join(os.tmpdir(), 'tracking-outside-'));
  t.after(() => fs.rmSync(outside, { recursive: true, force: true }));
  const cases = [
    ['baseline.yaml', value => { config.baseline = value; }],
    ['change.yaml', value => { config.changes = [value]; }],
    ['new.yaml', value => { config.scenarios[0].scenario = value; }]
  ];
  for (const [file, set] of cases) {
    const external = path.join(outside, file);
    fs.copyFileSync(path.join(dir, file), external);
    for (const value of [external, path.relative(dir, external), path.join(dir, file)]) {
      set(value); write();
      assert.throws(() => checkLocalEvidence(path.join(dir, 'config.yaml'), evidence),
        { code: 'LOCAL_INPUT_PATH' }, `${file}: ${value}`);
    }
    set(file); write();
  }
  const externalEvidence = path.join(outside, 'report.html');
  fs.copyFileSync(evidence, externalEvidence);
  assert.throws(() => checkLocalEvidence(path.join(dir, 'config.yaml'), externalEvidence),
    { code: 'LOCAL_INPUT_PATH' });
});

test('L2-LOCAL-018 config, contract, directory and evidence symlinks are rejected', t => {
  const { dir, config, write } = fixture(t);
  assert.equal(run(dir).status, 0);
  const { checkLocalEvidence } = require('../cli/src/local-evidence-check');
  const cfg = path.join(dir, 'config.yaml'), evidence = path.join(dir, 'docs/tracking/1-0-1/issue-182.html');
  fs.symlinkSync('config.yaml', path.join(dir, 'config-link.yaml'));
  assert.throws(() => checkLocalEvidence(path.join(dir, 'config-link.yaml'), evidence), { code: 'LOCAL_INPUT_TYPE' });
  fs.symlinkSync('baseline.yaml', path.join(dir, 'baseline-link.yaml'));
  config.baseline = 'baseline-link.yaml'; write();
  assert.throws(() => checkLocalEvidence(cfg, evidence), { code: 'LOCAL_INPUT_TYPE' });
  fs.mkdirSync(path.join(dir, 'contracts'));
  fs.copyFileSync(path.join(dir, 'baseline.yaml'), path.join(dir, 'contracts/baseline.yaml'));
  fs.symlinkSync('contracts', path.join(dir, 'linked-contracts'));
  config.baseline = 'linked-contracts/baseline.yaml'; write();
  assert.throws(() => checkLocalEvidence(cfg, evidence), { code: 'LOCAL_INPUT_TYPE' });
  config.baseline = 'baseline.yaml'; write();
  fs.symlinkSync(evidence, path.join(dir, 'report-link.html'));
  assert.throws(() => checkLocalEvidence(cfg, path.join(dir, 'report-link.html')), { code: 'LOCAL_INPUT_TYPE' });
});

test('L2-LOCAL-019 special files fail promptly without waiting for a FIFO writer',
  { skip: process.platform === 'win32' }, t => {
    const { dir, config, write } = fixture(t);
    assert.equal(run(dir).status, 0);
    const cfg = path.join(dir, 'config.yaml'), evidence = path.join(dir, 'docs/tracking/1-0-1/issue-182.html');
    const fifo = path.join(dir, 'input-fifo');
    assert.equal(spawnSync('mkfifo', [fifo]).status, 0);
    const check = (configPath, evidencePath) => {
      const result = spawnSync(process.execPath, [cli, 'check-local-evidence',
        `--config=${configPath}`, `--evidence=${evidencePath}`], { encoding: 'utf8', timeout: 2000 });
      assert.equal(result.error, undefined, 'checker must finish without a forced timeout');
      assert.equal(result.status, 1);
      assert.match(result.stderr, /LOCAL_INPUT_TYPE/);
    };
    check(fifo, evidence);
    config.baseline = 'input-fifo'; write(); check(cfg, evidence);
    config.baseline = 'baseline.yaml'; write(); check(cfg, fifo);
    check(cfg, path.join(dir, 'docs'));
  });

test('L2-LOCAL-020 config, contracts and HTML evidence have byte limits', t => {
  const { dir } = fixture(t);
  assert.equal(run(dir).status, 0);
  const { checkLocalEvidence } = require('../cli/src/local-evidence-check');
  const { CONTRACT_BYTES, EVIDENCE_BYTES } = require('../cli/src/local-input');
  const cfg = path.join(dir, 'config.yaml'), evidence = path.join(dir, 'docs/tracking/1-0-1/issue-182.html');
  for (const [file, limit] of [[cfg, CONTRACT_BYTES], [path.join(dir, 'baseline.yaml'), CONTRACT_BYTES],
    [path.join(dir, 'change.yaml'), CONTRACT_BYTES], [path.join(dir, 'new.yaml'), CONTRACT_BYTES], [evidence, EVIDENCE_BYTES]]) {
    const original = fs.readFileSync(file);
    fs.appendFileSync(file, ' '.repeat(limit + 1));
    try { assert.throws(() => checkLocalEvidence(cfg, evidence), { code: 'LOCAL_INPUT_TOO_LARGE' }, file); }
    finally { fs.writeFileSync(file, original); }
  }
  assert.equal(checkLocalEvidence(cfg, evidence).status, 'PASS');
});

test('L2-LOCAL-021 repeated small inputs cannot exceed the aggregate read limit', t => {
  const { dir } = fixture(t);
  const { localInputs, CONTRACT_BYTES, TOTAL_BYTES } = require('../cli/src/local-input');
  fs.writeFileSync(path.join(dir, 'payload.txt'), 'x'.repeat(CONTRACT_BYTES));
  const inputs = localInputs(path.join(dir, 'config.yaml'));
  for (let total = 0; total < TOTAL_BYTES; total += CONTRACT_BYTES) {
    assert.equal(inputs.reference('payload.txt').length, CONTRACT_BYTES);
  }
  assert.throws(() => inputs.reference('payload.txt'), { code: 'LOCAL_INPUT_TOO_LARGE' });
});

test('L2-LOCAL-022 nested relative inputs and absolute CLI report paths remain supported', t => {
  const { dir, config, write } = fixture(t);
  fs.mkdirSync(path.join(dir, 'contracts'));
  fs.mkdirSync(path.join(dir, 'scenarios'));
  for (const [source, destination] of [['baseline.yaml', 'contracts/baseline.yaml'], ['change.yaml', 'contracts/change.yaml'],
    ['new.yaml', 'scenarios/new.yaml'], ['old.yaml', 'scenarios/old.yaml']]) {
    fs.copyFileSync(path.join(dir, source), path.join(dir, destination));
  }
  config.baseline = 'contracts/baseline.yaml'; config.changes = ['contracts/change.yaml'];
  config.scenarios[0].scenario = 'scenarios/new.yaml'; config.scenarios[1].scenario = 'scenarios/old.yaml'; write();
  assert.equal(run(dir).status, 0);
  const { checkLocalEvidence } = require('../cli/src/local-evidence-check');
  assert.equal(checkLocalEvidence(path.join(dir, 'config.yaml'), path.join(dir, 'docs/tracking/1-0-1/issue-182.html')).status, 'PASS');
});

test('L2-LOCAL-023 a canonical report path works with an alias for the selected root', t => {
  const { dir } = fixture(t);
  assert.equal(run(dir).status, 0);
  const parent = fs.mkdtempSync(path.join(os.tmpdir(), 'tracking-root-alias-'));
  t.after(() => fs.rmSync(parent, { recursive: true, force: true }));
  const alias = path.join(parent, 'project');
  fs.symlinkSync(dir, alias);
  const { checkLocalEvidence } = require('../cli/src/local-evidence-check');
  const result = checkLocalEvidence(path.join(alias, 'config.yaml'),
    fs.realpathSync(path.join(dir, 'docs/tracking/1-0-1/issue-182.html')));
  assert.equal(result.status, 'PASS');
});

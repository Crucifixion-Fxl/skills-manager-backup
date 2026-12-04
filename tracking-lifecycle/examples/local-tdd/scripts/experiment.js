'use strict';
const fs = require('node:fs');
const path = require('node:path');
const os = require('node:os');
const assert = require('node:assert/strict');
const { spawnSync, execFileSync } = require('node:child_process');
const { api, waitFor, sendAndRead } = require('../src/micro');
const { uri } = require('../src/probe');
const root = path.resolve(__dirname, '..');
const evidence = path.join(root, 'evidence');
const cli = path.resolve(root, '../../cli/bin/events-tdd.js');
const image = 'snowplow/snowplow-micro:4.6.0';
const name = `tracking-tdd-182-${process.pid}`;
const result = { startedAt: new Date().toISOString(), node: process.version,
  platform: `${os.platform()}/${os.arch()}`, sdk: '4.6.8', image, cases: [], status: 'RUNNING' };
let owned = false;
let endpoint;
const temporaryFiles = [];
fs.mkdirSync(evidence, { recursive: true });
const save = (name, value) => fs.writeFileSync(path.join(evidence, name), typeof value === 'string' ? value.replace(/[\t ]+$/gm, '') : JSON.stringify(value, null, 2) + '\n');
const docker = (...args) => execFileSync('docker', args, { encoding: 'utf8', timeout: 120000 });
function execute(label, argv, expectedExit = 0, extraEnv = {}) {
  const run = spawnSync(process.execPath, argv, { cwd: root, encoding: 'utf8', timeout: 150000,
    env: { ...process.env, ...extraEnv }, maxBuffer: 8 * 1024 * 1024 });
  const output = (run.stdout || '') + (run.stderr || '');
  save(`${label}.log`, output);
  if (run.error) throw run.error;
  assert.equal(run.status, expectedExit, `${label}: unexpected exit\n${output}`);
  result.cases.push({ name: label, status: 'PASS', actualExit: run.status, log: `${label}.log` });
  console.log(`${label}: expected exit ${expectedExit}`);
  return output;
}
function temporary(name, content) {
  const filename = path.join(root, name);
  fs.writeFileSync(filename, content); temporaryFiles.push(filename); return filename;
}
function readCliReport(report) {
  return JSON.parse(fs.readFileSync(path.join(root, 'docs/tracking/1-0-0', report + '.json'), 'utf8'));
}
function verifyRegressionFailure(report, expectedCode) {
  const data = readCliReport(report);
  const rows = data.scenarios;
  assert.ok(Array.isArray(rows), 'CLI evidence must contain scenario results');
  assert.equal(rows.find(row => row.id === 'new-ready')?.status, 'PASS', 'new event still works');
  assert.equal(rows.find(row => row.id === 'regression-leave')?.status, 'FAIL', 'historical event regression is rejected');
  assert.equal(rows.find(row => row.id === 'regression-leave')?.error?.code, expectedCode);
  assert.equal(data.groups.new.status, 'PASS');
  assert.equal(data.groups.regression.status, 'FAIL');
  return data;
}
(async () => {
  try {
    const original = fs.readFileSync(path.join(root, 'src/session.js'), 'utf8');
    fs.mkdirSync(path.join(root, '.run'), { recursive: true });
    // Reproduce a TDD red/green cycle against unchanged tests using a temporary faulty business implementation.
    const duplicate = temporary('.run/duplicate-session.js', original.replace('!this.active || this.ready ||', '!this.active ||'));
    const red = execute('red-duplicate', ['--test', '--test-reporter=tap', 'test/business.test.js'], 1, { SESSION_MODULE: duplicate });
    assert.match(red, /not ok.*repeated ready and leave/);
    execute('green-business', ['--test', '--test-reporter=tap', 'test/business.test.js']);
    execute('local-cli', [cli, 'run-local', '--config=local.yaml']);
    for (const [label, replacement, expectedCode] of [
      ['historical-type', 'visible_elapsed_ms: String(this.clock() - this.startedAt)', 'FIELD_TYPE'],
      ['historical-required', '// visible_elapsed_ms deliberately absent in temporary regression', 'REQUIRED_FIELD']
    ]) {
      const broken = temporary(`.run/${label}-session.js`, original.replace('visible_elapsed_ms: this.clock() - this.startedAt', replacement));
      const report = `issue-182-${label}-failure`;
      const cfg = temporary(`.${label}.yaml`, fs.readFileSync(path.join(root, 'local.yaml'), 'utf8').replace('report: issue-182', `report: ${report}`));
      execute(label, [cli, 'run-local', `--config=${cfg}`], 1, { SESSION_MODULE: broken });
      const checked = verifyRegressionFailure(report, expectedCode);
      Object.assign(result.cases.at(-1), { new: checked.groups.new.status, regression: checked.groups.regression.status, errorCode: expectedCode });
    }
    docker('run', '-d', '--name', name, '--label', 'purpose=issue-182-local-tdd',
      '-p', '127.0.0.1::9090', '--mount', `type=bind,source=${path.join(root, 'schemas')},destination=/config/iglu-client-embedded/schemas,readonly`, image);
    owned = true;
    endpoint = `http://127.0.0.1:${docker('port', name, '9090/tcp').trim().split(':').at(-1)}`;
    await waitFor(() => api(endpoint, '/micro/all'), 60000);
    assert.deepEqual(await api(endpoint, '/micro/all'), { total: 0, good: 0, bad: 0 });
    execute('micro-cli', [cli, 'run-local', '--config=micro.yaml'], 0, { TRACKING_MICRO_ENDPOINT: endpoint });
    for (const [label, duration, pattern] of [
      ['invalid-type', '120', /ValidationError|ValidationCriterion|type/i],
      ['negative-duration', -1, /minimum|greater|bound/i]
    ]) {
      const checked = await sendAndRead({ endpoint,
        produce: async send => send({ schemaUri: uri('kbtv_video_first_frame'),
          fields: { playback_attempt_id: 'visit-1', initialize_elapsed_ms: duration }, contexts: [] }),
        expectedGood: 0, expectedBad: 1, errorPattern: pattern,
        save: raw => save(`micro-${label}.json`, raw)
      });
      result.cases.push({ name: `micro-${label}`, status: 'PASS', ...checked.delta });
      console.log(`micro-${label}: rejected by real Micro`);
    }
    result.status = 'PASS';
  } catch (error) {
    result.status = 'FAIL'; result.error = error.stack; process.exitCode = 1; console.error(error);
  } finally {
    if (owned) {
      const logs = spawnSync('docker', ['logs', name], { encoding: 'utf8', timeout: 10000 });
      save('micro-container.log', (logs.stdout || '') + (logs.stderr || ''));
      try { docker('rm', '-f', name); result.containerRemoved = true; }
      catch (error) { result.status = 'FAIL'; result.cleanupError = error.message; process.exitCode = 1; }
    }
    for (const filename of temporaryFiles) fs.rmSync(filename, { force: true });
    result.finishedAt = new Date().toISOString();
    save('experiment.json', result);
  }
})();

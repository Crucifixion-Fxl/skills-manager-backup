'use strict';
const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const { runLocal } = require('../cli/src/local-tdd');
const { checkLocalEvidence } = require('../cli/src/local-evidence-check');

test('report compares declared behavior with observations and catches a seconds-for-ms regression', async t => {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), 'behavior-review-'));
  t.after(() => fs.rmSync(root, { recursive: true, force: true }));
  const example = path.resolve(__dirname, '../examples/local-tdd');
  for (const entry of ['local.yaml', 'baseline.yaml', 'changes', 'scenarios', 'src', 'driver.js']) {
    fs.cpSync(path.join(example, entry), path.join(root, entry), { recursive: true });
  }
  const cfg = path.join(root, 'local.yaml');
  const good = await runLocal(cfg);
  assert.equal(checkLocalEvidence(cfg, good.evidencePath).status, 'PASS');
  const page = fs.readFileSync(good.evidencePath, 'utf8');
  const visible = page.split('</main>')[0];
  assert.match(visible, /第 950 毫秒连续退出两次/);
  assert.match(visible, /预期行为/);
  assert.match(visible, /实际记录/);
  assert.match(visible, /离开播放页/);
  const altered = page.replace(/(<script[^>]*id="tracking-evidence"[^>]*>)(.*?)<\/script>/s, (_, start, json) => {
    const report = JSON.parse(json);
    report.scenarios[0].action = '其他操作';
    return start + JSON.stringify(report) + '</script>';
  });
  fs.writeFileSync(good.evidencePath, altered);
  assert.throws(() => checkLocalEvidence(cfg, good.evidencePath), { code: 'EVIDENCE_COVERAGE' });
  const source = path.join(root, 'src/session.js');
  fs.writeFileSync(source, fs.readFileSync(source, 'utf8').replace('visible_elapsed_ms: this.clock() - this.startedAt',
    'visible_elapsed_ms: Math.floor((this.clock() - this.startedAt) / 1000)'));
  fs.writeFileSync(good.evidencePath, page);
  assert.equal(checkLocalEvidence(cfg, good.evidencePath).status, 'PASS');
  const broken = await runLocal(cfg);
  assert.equal(broken.groups.new.status, 'PASS');
  assert.equal(broken.groups.regression.status, 'FAIL');
  assert.equal(broken.status, 'FAIL');
  const failedPage = fs.readFileSync(broken.evidencePath, 'utf8').split('</main>')[0];
  assert.ok(failedPage.indexOf('第 950 毫秒') < failedPage.indexOf('120 毫秒后'));
  assert.match(failedPage, /1 项不符合预期，2 项符合预期/);
  assert.match(failedPage, /播放页停留时长应为 950 毫秒，实际为 0 毫秒/);
  assert.doesNotMatch(failedPage, /visible_elapsed_ms/);

  for (const control of [
    { guard: ' || this.ready', scenario: 'new-ready', error: 'EVENT_COUNT' },
    { guard: ' || this.attemptId !== attemptId', scenario: 'regression-reentry', error: 'FIELD_MISMATCH' }
  ]) {
    const original = fs.readFileSync(source, 'utf8');
    assert.ok(original.includes(control.guard));
    fs.writeFileSync(source, original.replace(control.guard, ''));
    const report = await runLocal(cfg);
    assert.equal(report.scenarios.find(row => row.id === control.scenario).error?.code, control.error);
    fs.writeFileSync(source, original);
  }
  const { prepare, verifyCapture } = require('../cli/src/local-tdd');
  const { contract, scenarios, config } = prepare(cfg);
  const captured = structuredClone(good.scenarios.find(row => row.id === 'regression-reentry').capture);
  const scenario = scenarios.find(row => row.id === 'regression-reentry').scenario;
  captured.events[1].fields.playback_attempt_id = 'visit-1';
  assert.throws(() => verifyCapture(scenario, captured, contract, config.version), { code: 'EVENT_SEQUENCE' });
  captured.events[1].fields.playback_attempt_id = 'visit-2';
  captured.events.reverse();
  assert.throws(() => verifyCapture(scenario, captured, contract, config.version), { code: 'EVENT_SEQUENCE' });
});

test('report matches unnamed page events in count and sequence', () => {
  const { behaviorView } = require('../cli/src/local-behavior-view');
  const page = { type: 'PAGE', trackerType: 'BASE', spm: ['home'] };
  const html = behaviorView({ status: 'PASS', version: '1-0-0', scenarios: [{
    id: 'view-home', action: '打开首页', purpose: 'regression', platform: 'node', status: 'PASS',
    expectations: [{ event: page, count: 1 }],
    sequence: [{ event: page }],
    capture: { events: [{ ...page, eventName: '' }] }
  }] });
  assert.match(html, /home 1 次/);
  assert.doesNotMatch(html, /不符合预期|有差异/);
});

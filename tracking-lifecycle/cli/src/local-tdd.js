'use strict';

const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const { spawn } = require('node:child_process');
const { isDeepStrictEqual } = require('node:util');
const { ContractError, parseContract, project, eventKey } = require('./contracts');
const { verifyLocal } = require('./verification');
const { schemaPath } = require('./release');
const { writeLocalEvidence } = require('./local-evidence');
const { localInputs } = require('./local-input');
const { gitlabCandidate, assertTrackedInputs } = require('./local-ci');
const { selectImpact } = require('./local-impact');
const fail = (code, message) => { throw new ContractError(code, message); };

function prepare(configPath) {
  const inputs = localInputs(configPath);
  const { root } = inputs;
  const config = parseContract(inputs.config());
  if (config.schemaVersion !== 1 || config.kind !== 'localTdd' || !/^\d+-\d+-\d+$/.test(config.version || '') ||
      !/^[a-zA-Z0-9][a-zA-Z0-9._-]*$/.test(config.report || '') || typeof config.baseline !== 'string' ||
      !Array.isArray(config.changes) || config.changes.some(x => typeof x !== 'string') ||
      !Array.isArray(config.scenarios) || !config.scenarios.length) {
    fail('INVALID_LOCAL_CONFIG', 'localTdd requires version, report, baseline, changes and scenarios');
  }
  const baseline = parseContract(inputs.reference(config.baseline));
  const contract = project(baseline, config.changes.map(file => parseContract(inputs.reference(file))));
  const key = event => eventKey(contract.application, event);
  const oldKeys = new Set(baseline.events.map(key));
  const candidateKeys = new Set(contract.events.map(key));
  const covered = { new: new Set(), regression: new Set() };
  const ids = new Set();
  const scenarios = config.scenarios.map(entry => {
    if (!entry || typeof entry.id !== 'string' || !/^[a-zA-Z0-9][a-zA-Z0-9._-]*$/.test(entry.id) || ids.has(entry.id) ||
        !['new', 'regression'].includes(entry.purpose) || typeof entry.platform !== 'string' || !entry.platform ||
        typeof entry.scenario !== 'string' || !Array.isArray(entry.argv) || !entry.argv.length ||
        !entry.argv[0] || entry.argv.some(arg => typeof arg !== 'string') ||
        (entry.timeoutMs != null && (!Number.isInteger(entry.timeoutMs) || entry.timeoutMs < 1))) {
      fail('INVALID_LOCAL_CONFIG', 'each scenario needs a unique id, purpose, platform, scenario path and argv');
    }
    ids.add(entry.id);
    const scenario = parseContract(inputs.reference(entry.scenario));
    if (scenario.host !== contract.host || String(scenario.applicationId) !== String(contract.applicationId) ||
        scenario.schemaVersion !== 1 || scenario.kind !== 'scenario' || !Array.isArray(scenario.expectations) ||
        !scenario.expectations.length || scenario.expectations.some(e => !Number.isInteger(e.count) || e.count < 0)) {
      fail('INVALID_SCENARIO', `${entry.id}: scenario scope and nonnegative counts required`);
    }
    for (const expectation of scenario.expectations) {
      const identity = key(expectation.event);
      if (!candidateKeys.has(identity) && expectation.count > 0) fail('UNDECLARED_EVENT', `${entry.id}: expectation is absent from candidate`);
      if (expectation.count > 0) covered[entry.purpose].add(identity);
    }
    const sequence = scenario.sequence;
    if (sequence !== undefined && (!Array.isArray(sequence) || !sequence.length || sequence.some(step =>
      !step?.event || !candidateKeys.has(key(step.event)) ||
      (step.fields !== undefined && (!step.fields || typeof step.fields !== 'object' || Array.isArray(step.fields)))))) {
      fail('INVALID_SCENARIO', `${entry.id}: sequence requires known events and optional field mappings`);
    }
    const contexts = entry.contexts ?? [];
    if (!Array.isArray(contexts) || contexts.some(c => typeof c.schema !== 'string' || !c.schema.startsWith('iglu:') ||
        (c.fields !== undefined && (!c.fields || typeof c.fields !== 'object' || Array.isArray(c.fields))))) {
      fail('INVALID_LOCAL_CONFIG', `${entry.id}: contexts require schema and optional fields mapping`);
    }
    return { ...entry, contexts, scenario };
  });
  for (const identity of candidateKeys) {
    const purpose = oldKeys.has(identity) ? 'regression' : 'new';
    if (!covered[purpose].has(identity)) fail(purpose === 'new' ? 'NEW_EVENT_COVERAGE' : 'REGRESSION_COVERAGE',
      `${identity}: missing positive ${purpose} scenario`);
  }
  return { root, config, contract, scenarios, inputs };
}

function verifyCapture(scenario, capture, contract, version, contexts = []) {
  const result = verifyLocal(scenario, capture, contract, { allowZeroExpectations: true });
  if (scenario.sequence) {
    const key = event => eventKey(contract.application, event);
    if (scenario.sequence.length !== capture.events.length || scenario.sequence.some((step, index) => {
      const row = capture.events[index];
      return key(step.event) !== key(row) || Object.entries(step.fields || {}).some(([field, value]) =>
        !isDeepStrictEqual(row.fields[field], value));
    })) fail('EVENT_SEQUENCE', 'captured event order or per-occurrence fields differ from scenario');
  }
  const events = new Map(contract.events.map(e => [eventKey(contract.application, e), e]));
  for (const row of capture.events) {
    const expected = events.get(eventKey(contract.application, row));
    if (row.schemaVersion !== version) fail('SCHEMA_VERSION', `${row.eventName || row.spm}: expected ${version}`);
    if (row.schemaUri !== `iglu:${schemaPath(contract.application, expected, version)}`) fail('SCHEMA_URI', 'schema URI differs from selected contract');
    for (const wanted of contexts) {
      const found = row.contexts?.filter(c => c.schema === wanted.schema) || [];
      if (found.length !== 1) fail('CONTEXT_MISSING', `${wanted.schema}: expected one context, got ${found.length}`);
      for (const [field, value] of Object.entries(wanted.fields || {})) {
        if (!isDeepStrictEqual(found[0].data?.[field], value)) fail('CONTEXT_FIELD', `${wanted.schema}: ${field}`);
      }
    }
  }
  return result;
}

function execute(argv, { root, env, timeoutMs }) {
  return new Promise(resolve => {
    const child = spawn(argv[0], argv.slice(1), { cwd: root, env, shell: false, detached: true, stdio: ['ignore', 'pipe', 'pipe'] });
    let stdout = '', stderr = '', timedOut = false, spawnError;
    let cleanup = Promise.resolve();
    let logTruncated = false;
    const append = (current, chunk) => { const value = current + chunk.toString(); if (value.length > 131072) logTruncated = true; return value.slice(-131072); };
    child.stdout.on('data', data => { stdout = append(stdout, data); });
    child.stderr.on('data', data => { stderr = append(stderr, data); });
    const kill = signal => {
      try { if (child.pid) process.kill(-child.pid, signal); }
      catch (error) { if (error.code !== 'ESRCH') stderr = append(stderr, `\ncleanup: ${error.message}`); }
    };
    const timer = setTimeout(() => {
      timedOut = true;
      // The process group can outlive its leader and the leader's stdio streams.
      cleanup = new Promise(done => setTimeout(() => { kill('SIGKILL'); done(); }, 500));
      kill('SIGTERM');
    }, timeoutMs);
    child.on('error', error => { spawnError = error.message; });
    child.on('close', async (code, signal) => {
      clearTimeout(timer);
      await cleanup;
      resolve({ code, signal, stdout, stderr, timedOut, spawnError, logTruncated });
    });
  });
}

async function runLocal(configPath, env = process.env, { ci = false, evidenceDir, impactPolicy } = {}) {
  let prepared, candidate, impact;
  try {
    if (ci) candidate = gitlabCandidate(configPath, env, { running: true });
    if (!['darwin', 'linux'].includes(process.platform)) {
      fail('UNSUPPORTED_HOST_PLATFORM', 'run-local requires macOS or Linux for process-group cleanup');
    }
    prepared = prepare(configPath);
    if (ci) assertTrackedInputs(configPath, prepared.config);
    if (impactPolicy !== undefined) impact = selectImpact(configPath, prepared.config, candidate, impactPolicy);
  }
  catch (error) {
    if (ci && !candidate) throw error;
    // If the output identity is readable, invalidate an older PASS even on config errors.
    try {
      const config = parseContract(localInputs(configPath).config());
      if (/^\d+-\d+-\d+$/.test(config.version || '') && /^[a-zA-Z0-9][a-zA-Z0-9._-]*$/.test(config.report || '')) {
        writeLocalEvidence({ schemaVersion: 1, kind: 'localTddEvidence', version: config.version, report: config.report,
          status: 'FAIL', ci: candidate, startedAt: new Date().toISOString(), platformStatus: 'NOT_RUN', stagingStatus: 'NOT_RUN',
          error: { code: error.code || 'CONFIG_ERROR', message: error.message }, scenarios: [] },
        path.resolve(path.dirname(path.resolve(configPath)), evidenceDir ?? config.evidenceDir ?? 'docs/tracking', config.version));
      }
    } catch { /* Original configuration error remains the command failure. */ }
    throw error;
  }
  const { root, config, contract, scenarios } = prepared;
  const outputDir = path.resolve(root, evidenceDir ?? config.evidenceDir ?? 'docs/tracking', config.version);
  const report = { schemaVersion: 1, kind: 'localTddEvidence', version: config.version, report: config.report,
    application: contract.application, applicationId: contract.applicationId, host: contract.host,
    ci: candidate, impact, startedAt: new Date().toISOString(), status: 'RUNNING', platformStatus: 'NOT_RUN', stagingStatus: 'NOT_RUN', scenarios: [] };
  const evidencePath = path.join(outputDir, `${config.report}.html`);
  if (impact?.status === 'SKIP') {
    report.status = 'SKIP';
    report.reason = 'No tracking impact in the candidate diff';
    report.finishedAt = new Date().toISOString();
    writeLocalEvidence(report, outputDir);
    return { ...report, evidencePath };
  }
  // Replace a previous PASS before running drivers; an interrupted run stays RUNNING.
  writeLocalEvidence(report, outputDir);
  for (const entry of scenarios) {
    const temp = fs.mkdtempSync(path.join(os.tmpdir(), 'tracking-capture-'));
    const capturePath = path.join(temp, 'capture.json');
    const row = { id: entry.id, purpose: entry.purpose, platform: entry.platform, startedAt: new Date().toISOString(), status: 'FAIL' };
    row.action = entry.scenario.action;
    row.expectations = entry.scenario.expectations;
    row.sequence = entry.scenario.sequence;
    try {
      const execution = await execute(entry.argv, { root, timeoutMs: entry.timeoutMs || 60000,
        env: { ...env, TRACKING_CAPTURE_PATH: capturePath, TRACKING_SCHEMA_VERSION: config.version,
          TRACKING_SCENARIO_ID: entry.id, TRACKING_PLATFORM: entry.platform } });
      Object.assign(row, { stdout: execution.stdout, stderr: execution.stderr, logTruncated: execution.logTruncated,
        exitCode: execution.code });
      let captureError;
      if (fs.existsSync(capturePath)) {
        try { row.capture = JSON.parse(fs.readFileSync(capturePath, 'utf8')); }
        catch (error) { captureError = error; }
      }
      if (execution.timedOut) fail('DRIVER_TIMEOUT', `${entry.id}: exceeded ${entry.timeoutMs || 60000}ms`);
      if (execution.spawnError || execution.code !== 0) fail('DRIVER_FAILED', execution.spawnError || `${entry.id}: exit ${execution.code}, signal ${execution.signal}`);
      if (captureError) fail('CAPTURE_INVALID', captureError.message);
      if (!row.capture) fail('CAPTURE_MISSING', `${entry.id}: driver did not produce a capture`);
      row.result = verifyCapture(entry.scenario, row.capture, contract, config.version, entry.contexts);
      row.status = 'PASS';
    } catch (error) { row.error = { code: error.code || 'UNEXPECTED_ERROR', message: error.message }; }
    finally {
      try { fs.rmSync(temp, { recursive: true, force: true }); }
      catch (error) { row.cleanupError = error.message; row.status = 'FAIL'; }
      row.finishedAt = new Date().toISOString(); report.scenarios.push(row);
      writeLocalEvidence(report, outputDir);
    }
  }
  report.groups = Object.fromEntries(['new', 'regression'].map(purpose => {
    const cases = report.scenarios.filter(s => s.purpose === purpose);
    return [purpose, { status: !cases.length ? 'NOT_APPLICABLE' : cases.every(s => s.status === 'PASS') ? 'PASS' : 'FAIL',
      passed: cases.filter(s => s.status === 'PASS').length, total: cases.length }];
  }));
  report.status = report.scenarios.every(s => s.status === 'PASS') ? 'PASS' : 'FAIL';
  if (ci) {
    try {
      const after = gitlabCandidate(configPath, env, { running: true });
      if (!isDeepStrictEqual(after, candidate)) fail('CI_CHECKOUT', 'candidate or tool checkout changed during execution');
    }
    catch (error) {
      report.status = 'FAIL';
      report.error = { code: error.code, message: error.message };
    }
  }
  report.finishedAt = new Date().toISOString();
  writeLocalEvidence(report, outputDir);
  return { ...report, evidencePath };
}

module.exports = { runLocal, verifyCapture, prepare };

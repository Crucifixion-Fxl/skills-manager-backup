'use strict';
const path = require('node:path');
const { isDeepStrictEqual } = require('node:util');
const { gitlabCandidate, assertTrackedInputs } = require('./local-ci');
const { selectImpact } = require('./local-impact');
const { ContractError } = require('./contracts');
const { prepare, verifyCapture } = require('./local-tdd');
const { writeLocalEvidence } = require('./local-evidence');
function noChanges(configPath, reason) {
  if (typeof reason !== 'string' || !reason.trim()) throw new ContractError('SKIP_REASON', 'no-change evidence requires a reason');
  const { root, config, contract } = prepare(configPath);
  const report = { schemaVersion: 1, kind: 'localTddEvidence', version: config.version, report: config.report,
    application: contract.application, applicationId: contract.applicationId, host: contract.host,
    startedAt: new Date().toISOString(), finishedAt: new Date().toISOString(), status: 'SKIP', reason,
    platformStatus: 'NOT_RUN', stagingStatus: 'NOT_RUN', scenarios: [],
    groups: { new: { status: 'SKIP', total: 0, passed: 0 }, regression: { status: 'SKIP', total: 0, passed: 0 } } };
  const dir = path.resolve(root, config.evidenceDir || 'docs/tracking', config.version);
  writeLocalEvidence(report, dir);
  return { ...report, evidencePath: path.join(dir, `${config.report}.html`) };
}
function readEvidence(html) {
  const blocks = [...html.matchAll(/<script\b[^>]*\bid=["']tracking-evidence["'][^>]*>([\s\S]*?)<\/script>/gi)];
  if (blocks.length !== 1) throw new ContractError('EVIDENCE_FORMAT', 'one tracking-evidence JSON block required');
  let report;
  try { report = JSON.parse(blocks[0][1]); }
  catch { throw new ContractError('EVIDENCE_FORMAT', 'invalid tracking-evidence JSON'); }
  if (!report || typeof report !== 'object' || Array.isArray(report)) {
    throw new ContractError('EVIDENCE_FORMAT', 'invalid tracking-evidence report');
  }
  return report;
}

function checkLocalEvidence(configPath, evidencePath, { ci = false, env = process.env, impactPolicy } = {}) {
  const { config, contract, scenarios, inputs } = prepare(configPath);
  const report = readEvidence(inputs.evidence(evidencePath));
  const candidate = ci ? gitlabCandidate(configPath, env) : undefined;
  if (candidate && !isDeepStrictEqual(report.ci, candidate)) {
    throw new ContractError('EVIDENCE_CANDIDATE', 'report candidate or GitLab job differs from this run');
  }
  const impact = impactPolicy !== undefined ? selectImpact(configPath, config, candidate, impactPolicy) : undefined;
  if (candidate) {
    assertTrackedInputs(configPath, config);
    if (!isDeepStrictEqual(report.impact, impact)) {
      throw new ContractError('EVIDENCE_IMPACT', 'report impact differs from the independently computed candidate diff');
    }
  }
  const expectedStatus = impact?.status === 'SKIP' ? 'SKIP' : 'PASS';
  if (report.schemaVersion !== 1 || report.kind !== 'localTddEvidence' || report.status !== expectedStatus || !report.finishedAt) {
    throw new ContractError('EVIDENCE_NOT_PASS', 'tracking evidence did not complete with the independently expected result');
  }
  if (report.version !== config.version || report.host !== contract.host || report.application !== contract.application ||
      String(report.applicationId) !== String(contract.applicationId)) {
    throw new ContractError('EVIDENCE_VERSION', 'evidence application or schema version differs from selected contract');
  }
  if (expectedStatus === 'SKIP') {
    if (!Array.isArray(report.scenarios) || report.scenarios.length || report.groups || report.error) {
      throw new ContractError('EVIDENCE_IMPACT', 'skip evidence must contain no executed scenarios or failure');
    }
    return { status: 'SKIP', ci: candidate, impact };
  }
  if (!Array.isArray(report.scenarios) || report.scenarios.length !== scenarios.length ||
      new Set(report.scenarios.map(s => s.id)).size !== scenarios.length) {
    throw new ContractError('EVIDENCE_COVERAGE', 'evidence scenarios differ from configured new/regression scenarios');
  }
  for (const scenario of scenarios) {
    const row = report.scenarios.find(s => s.id === scenario.id);
    if (!row || row.platform !== scenario.platform || row.purpose !== scenario.purpose || row.status !== 'PASS' ||
        row.exitCode !== 0 || row.error || row.cleanupError) {
      throw new ContractError('EVIDENCE_COVERAGE', `${scenario.id}: passing scenario on the configured platform required`);
    }
    verifyCapture(scenario.scenario, row.capture, contract, config.version, scenario.contexts);
    if ((ci || row.action !== undefined || row.expectations !== undefined || row.sequence !== undefined) &&
        (!isDeepStrictEqual(row.action, scenario.scenario.action) || !isDeepStrictEqual(row.expectations, scenario.scenario.expectations) ||
         !isDeepStrictEqual(row.sequence, scenario.scenario.sequence))) {
      throw new ContractError('EVIDENCE_COVERAGE', `${scenario.id}: reported behavior differs from scenario`);
    }
  }
  for (const purpose of ['new', 'regression']) {
    const total = scenarios.filter(s => s.purpose === purpose).length;
    const group = report.groups?.[purpose];
    if (!group || group.status !== (total ? 'PASS' : 'NOT_APPLICABLE') || group.total !== total || group.passed !== total) {
      throw new ContractError('EVIDENCE_COVERAGE', `${purpose}: group summary differs from executed scenarios`);
    }
  }
  return { status: 'PASS', version: config.version, groups: report.groups, scenarios: scenarios.length,
    platformStatus: 'NOT_CHECKED', stagingStatus: 'NOT_CHECKED', ci: candidate, impact };
}
module.exports = { noChanges, checkLocalEvidence, readEvidence };

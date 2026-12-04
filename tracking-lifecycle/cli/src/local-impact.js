'use strict';

const fs = require('node:fs');
const path = require('node:path');
const { ContractError, parseContract } = require('./contracts');
const { gitAt, configInputs } = require('./local-ci');

const validPath = value => typeof value === 'string' && value.length > 0 && !/[\x00-\x1f\\:]/.test(value) &&
  value.split('/').every((part, index, parts) => part !== '.' && part !== '..' && (part || index === parts.length - 1)) &&
  !value.startsWith('/');
const validScenarios = rows => Array.isArray(rows) && rows.length > 0 && rows.every(row =>
  row && typeof row.id === 'string' && /^[a-zA-Z0-9][a-zA-Z0-9._-]*$/.test(row.id) &&
  typeof row.platform === 'string' && row.platform.trim() === row.platform && row.platform.length > 0);
const scenarioKey = ({ id, platform }) => JSON.stringify([id, platform]);
const matches = (pattern, file) => pattern.endsWith('/') ? file.startsWith(pattern) : file === pattern;

function selectImpact(configPath, config, candidate, policyFile) {
  if (!candidate || !validPath(policyFile) || policyFile.endsWith('/')) {
    throw new ContractError('IMPACT_CONFIG', '--impact requires CI mode and a repository-relative policy file');
  }
  const directory = path.dirname(path.resolve(configPath));
  const root = gitAt(directory, 'rev-parse', '--show-toplevel').trim();
  const base = candidate.targetCommit || candidate.diffBase;
  let source;
  try {
    if (gitAt(root, 'cat-file', '-t', `${base}:${policyFile}`).trim() !== 'blob' ||
        !gitAt(root, '--literal-pathspecs', 'ls-tree', base, '--', policyFile).startsWith('100')) throw new Error('expected regular policy');
    source = gitAt(root, 'show', `${base}:${policyFile}`);
  } catch {
    throw new ContractError('IMPACT_POLICY', 'impact policy must be a regular file in the comparison commit, available in the checkout');
  }
  const policy = parseContract(source);
  const fallback = new Map(validScenarios(policy.fallback) ? policy.fallback.map(row => [scenarioKey(row), row]) : []);
  if (policy.schemaVersion !== 1 || policy.kind !== 'localTrackingImpact' || !fallback.size ||
      !Array.isArray(policy.ignore) || !policy.ignore.every(validPath) ||
      !Array.isArray(policy.rules) || policy.rules.some(rule =>
        !Array.isArray(rule?.paths) || !rule.paths.length || !rule.paths.every(validPath) ||
        !validScenarios(rule.scenarios) || rule.scenarios.some(row => !fallback.has(scenarioKey(row))))) {
    throw new ContractError('IMPACT_POLICY', 'invalid impact policy or a rule is missing from the fallback scenarios');
  }

  // With rename detection disabled, moves cover both the old and new paths.
  const paths = gitAt(root, 'diff', '--name-only', '--no-renames', '--no-ext-diff', '-z', base, candidate.commit, '--')
    .split('\0').filter(Boolean);
  const protectedFiles = new Set([policyFile, ...configInputs(configPath, config)
    .map(file => path.relative(root, path.join(fs.realpathSync(directory), path.relative(directory, file))))]);
  const selected = new Set();
  let usedFallback = false;
  for (const file of paths) {
    if (protectedFiles.has(file)) {
      usedFallback = true;
      continue;
    }
    const rules = policy.rules.filter(rule => rule.paths.some(pattern => matches(pattern, file)));
    if (rules.length) {
      for (const { scenarios } of rules) for (const row of scenarios) selected.add(scenarioKey(row));
    } else if (!policy.ignore.some(pattern => matches(pattern, file))) {
      usedFallback = true;
    }
  }
  const required = [...fallback.entries()].filter(([key]) => usedFallback || selected.has(key))
    .map(([, { id, platform }]) => ({ id, platform }));
  const configured = new Set(config.scenarios.map(scenarioKey));
  const missing = required.filter(row => !configured.has(scenarioKey(row)));
  if (missing.length) {
    throw new ContractError('IMPACT_COVERAGE', 'missing configured scenario/platform: ' +
      missing.map(({ id, platform }) => `${id}/${platform}`).join(', '));
  }
  return { policy: policyFile, base, paths, usedFallback, required, status: required.length ? 'RUN' : 'SKIP' };
}

module.exports = { selectImpact };

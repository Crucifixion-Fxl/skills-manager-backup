'use strict';

const { execFileSync } = require('node:child_process');
const path = require('node:path');
const { ContractError } = require('./contracts');

function gitAt(directory, ...args) {
  try {
    return execFileSync('git', ['-C', directory, ...args], {
      encoding: 'utf8', stdio: ['ignore', 'pipe', 'pipe'], maxBuffer: 1024 * 1024
    });
  } catch {
    throw new ContractError('CI_CHECKOUT', 'could not read bounded Git data from the candidate or runner tool');
  }
}

function gitlabCandidate(configPath, env, { running = false } = {}) {
  const sha = /^[0-9a-f]{40}$/;
  const id = /^[1-9][0-9]*$/;
  const {
    GITLAB_CI, CI_PIPELINE_SOURCE, CI_COMMIT_SHA: commit,
    CI_MERGE_REQUEST_DIFF_BASE_SHA: diffBase, CI_MERGE_REQUEST_TARGET_BRANCH_SHA: targetCommit,
    CI_MERGE_REQUEST_EVENT_TYPE: eventType, CI_MERGE_REQUEST_IID: mr,
    CI_PROJECT_ID: projectId, CI_PIPELINE_ID: pipelineId, CI_JOB_ID: jobId, CI_JOB_URL: jobUrl
  } = env;
  if (GITLAB_CI !== 'true' || CI_PIPELINE_SOURCE !== 'merge_request_event' ||
      !sha.test(commit || '') || !sha.test(diffBase || '') ||
      !['detached', 'merged_result', 'merge_train'].includes(eventType) ||
      (eventType !== 'detached' && !sha.test(targetCommit || '')) ||
      (targetCommit && !sha.test(targetCommit)) || ![mr, projectId, pipelineId, jobId].every(value => id.test(value || '')) ||
      typeof jobUrl !== 'string' || !jobUrl.endsWith('/-/jobs/' + jobId)) {
    throw new ContractError('CI_IDENTITY', 'GitLab MR candidate, diff base, pipeline and job identity are required');
  }

  const project = path.dirname(path.resolve(configPath));
  const tool = path.resolve(__dirname, '../..');
  if (gitAt(project, 'rev-parse', 'HEAD').trim() !== commit) {
    throw new ContractError('CI_CHECKOUT', 'config checkout HEAD differs from the GitLab candidate');
  }
  const toolCommit = gitAt(tool, 'rev-parse', 'HEAD').trim();
  if (running) {
    const clean = dir => !gitAt(dir, 'status', '--porcelain', '--untracked-files=no');
    if (!clean(project) || !clean(tool)) {
      throw new ContractError('CI_CHECKOUT', 'run tracking scenarios from a clean candidate and pinned runner tool');
    }
  }

  return { provider: 'gitlab', commit, diffBase, targetCommit: targetCommit || null,
    eventType, mr, projectId, pipelineId, jobId, jobUrl, toolCommit };
}

function configInputs(configPath, config) {
  const root = path.dirname(path.resolve(configPath));
  return [path.basename(configPath), config.baseline, ...config.changes, ...config.scenarios.map(entry => entry.scenario)]
    .map(file => path.resolve(root, file));
}

function assertTrackedInputs(configPath, config) {
  const directory = path.dirname(path.resolve(configPath));
  const files = [...new Set(configInputs(configPath, config).map(file => path.relative(directory, file)))];
  try {
    gitAt(directory, '--literal-pathspecs', 'ls-files', '--error-unmatch', '-z', '--', ...files);
  } catch {
    throw new ContractError('CI_INPUT_UNTRACKED', 'commit the local config, baseline, changes and scenario inputs before running the CI gate');
  }
}

module.exports = { gitlabCandidate, gitAt, assertTrackedInputs, configInputs };

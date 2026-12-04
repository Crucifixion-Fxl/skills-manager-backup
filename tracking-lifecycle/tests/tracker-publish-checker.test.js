const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const { spawnSync } = require('node:child_process');

const root = path.resolve(__dirname, '..');
const checker = path.join(root, 'scripts/tracker-publish-check.js');

test('preflight checks the local yaml API without a token or platform request', () => {
  const result = spawnSync(process.execPath, [checker, '--preflight'], {
    encoding: 'utf8',
    env: {
      PATH: process.env.PATH,
      ...(process.env.NODE_PATH ? { NODE_PATH: process.env.NODE_PATH } : {}),
      TRACKING_PLATFORM_BASE_URL: 'http://127.0.0.1:1',
    },
  });

  assert.equal(result.status, 0, result.stderr);
  assert.deepEqual(JSON.parse(result.stdout), {
    status: 'ready',
    checker: 'tracker-publish-check',
    dependency: 'yaml',
    required_api: 'parseDocument',
  });
});

test('a missing yaml dependency is reported as checker tooling failure', t => {
  const runtime = fs.mkdtempSync(path.join(os.tmpdir(), 'tracker-checker-runtime-'));
  t.after(() => fs.rmSync(runtime, { recursive: true, force: true }));
  const scripts = path.join(runtime, 'scripts');
  const cli = path.join(runtime, 'cli/src');
  fs.mkdirSync(scripts, { recursive: true });
  fs.mkdirSync(cli, { recursive: true });
  fs.copyFileSync(checker, path.join(scripts, 'tracker-publish-check.js'));
  fs.copyFileSync(path.join(root, 'cli/src/endpoint.js'), path.join(cli, 'endpoint.js'));
  fs.copyFileSync(path.join(root, 'cli/src/contracts.js'), path.join(cli, 'contracts.js'));

  const result = spawnSync(process.execPath, [path.join(scripts, 'tracker-publish-check.js'), '--preflight'], {
    encoding: 'utf8',
    env: { PATH: process.env.PATH },
  });

  assert.equal(result.status, 5);
  assert.deepEqual(JSON.parse(result.stderr), {
    status: 'tooling_error',
    code: 'CHECKER_DEPENDENCY_UNAVAILABLE',
    dependency: 'yaml',
  });
});

test('an unavailable setup preflight blocks the check as a tooling gap', () => {
  const result = spawnSync(process.execPath, [checker], {
    encoding: 'utf8',
    env: {
      PATH: process.env.PATH,
      ...(process.env.NODE_PATH ? { NODE_PATH: process.env.NODE_PATH } : {}),
      CODE_REVIEW_TRACKER_PUBLISH_CHECKER_PREFLIGHT: 'unavailable',
    },
  });

  assert.equal(result.status, 5);
  assert.deepEqual(JSON.parse(result.stderr), {
    status: 'tooling_error',
    code: 'CHECKER_PREFLIGHT_UNAVAILABLE',
    dependency: 'yaml',
    required_api: 'parseDocument',
  });
});

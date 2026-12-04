'use strict';
const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const { spawnSync } = require('node:child_process');

test('local test command produces one readable report for pass and fail', t => {
  const workspace = fs.mkdtempSync(path.join(os.tmpdir(), 'tracking-mr-local-'));
  t.after(() => fs.rmSync(workspace, { recursive: true, force: true }));
  const cli = path.resolve(__dirname, '../cli/bin/local-tracking-evidence.js');
  const reportDir = path.join(workspace, '.tracking-mr');
  for (const [code, expected] of [[0, '通过'], [7, '失败']]) {
    const run = spawnSync(process.execPath, [cli, '--scope=退出播放页 <旧值>', '--',
      process.execPath, '-e', 'console.log("本地运行日志");process.exit(' + code + ')'],
    { cwd: workspace, encoding: 'utf8' });
    assert.equal(run.status, code, run.stderr);
    assert.match(run.stdout, /本地运行日志/);
    assert.deepEqual(fs.readdirSync(reportDir), ['tracking-evidence.md']);
    const markdown = fs.readFileSync(path.join(reportDir, 'tracking-evidence.md'), 'utf8');
    assert.ok(markdown.includes('- 执行结果：' + expected));
    assert.match(markdown, /^<!-- tracking-evidence:start -->/);
    assert.match(markdown, /退出播放页 &lt;旧值&gt;/);
    assert.doesNotMatch(markdown, /本地运行日志/);
  }
});

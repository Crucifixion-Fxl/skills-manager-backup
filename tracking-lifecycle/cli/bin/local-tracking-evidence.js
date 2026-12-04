#!/usr/bin/env node
'use strict';

const { spawnSync } = require('node:child_process');
const fs = require('node:fs');
const path = require('node:path');
const { parseArgs } = require('node:util');

const escape = value => value.replace(/[&<>"']/g, char => ({
  '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'
})[char]);

function main(argv) {
  const separator = argv.indexOf('--');
  if (separator < 0 || separator === argv.length - 1) {
    throw Error('用法：local-tracking-evidence --scope="场景与预期" [--out=文件] -- 测试命令 参数');
  }
  const { values } = parseArgs({
    args: argv.slice(0, separator),
    options: {
      scope: { type: 'string' },
      out: { type: 'string', default: '.tracking-mr/tracking-evidence.md' }
    }
  });
  const scope = values.scope?.trim().replace(/\s+/g, ' ');
  if (!scope) throw Error('请说明本次核对的场景与预期（--scope）');

  const report = path.resolve(values.out);
  fs.mkdirSync(path.dirname(report), { recursive: true });
  fs.rmSync(report, { force: true });
  const [command, ...args] = argv.slice(separator + 1);
  const run = spawnSync(command, args, { stdio: 'inherit' });
  if (run.error) console.error('测试命令无法启动：' + run.error.message);
  const status = run.error || run.signal ? '未完成' : run.status === 0 ? '通过' : '失败';

  // 报告仅归档检查范围和结果，命令日志留在本机。
  const markdown = [
    '<!-- tracking-evidence:start -->',
    '### 本地埋点验证',
    '',
    '- 检查范围：' + escape(scope),
    '- 执行结果：' + status,
    '<!-- tracking-evidence:end -->',
    ''
  ].join('\n');
  fs.writeFileSync(report, markdown, 'utf8');
  console.log('埋点证据：' + report);
  return run.status ?? 1;
}

try {
  process.exitCode = main(process.argv.slice(2));
} catch (error) {
  console.error(error.message);
  process.exitCode = 1;
}

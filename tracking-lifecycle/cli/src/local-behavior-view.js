'use strict';

const { isDeepStrictEqual } = require('node:util');

const escape = value => String(value).replace(/[&<>"']/g, char => ({
  '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'
})[char]);

function provenance(report) {
  if (!report.ci) return '';
  const { commit, diffBase, targetCommit, toolCommit, jobUrl } = report.ci;
  const scope = report.impact
    ? '<p>变更范围核对 ' + (report.impact.status === 'SKIP' ? '可跳过' : '必跑 ' + report.impact.required.length + ' 个场景') +
      ' · 比较基线 <code>' + escape(report.impact.base) + '</code></p>'
    : '';
  return '<details><summary>查看候选与执行来源</summary><p>候选 <code>' + escape(commit) +
    '</code><br>变更基线 <code>' + escape(diffBase) + '</code>' +
    (targetCommit ? '<br>目标提交 <code>' + escape(targetCommit) + '</code>' : '') +
    '<br>执行器 <code>' + escape(toolCommit) + '</code><br>GitLab 作业 ' + escape(jobUrl) + '</p>' + scope + '</details>';
}

function identity(event) {
  return JSON.stringify([event?.type, event?.trackerType, event?.spm, event?.eventName || '']);
}

function label(text, fallback) {
  return typeof text === 'string' && text.trim() ? text : fallback;
}

function name(event) {
  return event?.eventName || (Array.isArray(event?.spm) && event.spm.join(' · ')) || '未知事件';
}

function valueText(value, unit) {
  if (value === undefined) return '未记录';
  if (value === null) return '空值';
  if (typeof value === 'number' && unit) return value + ' ' + unit;
  if (typeof value === 'string') return '“' + value + '”';
  return JSON.stringify(value);
}

// Read expectations from the scenario and observations from the capture independently.
function compare(row) {
  const events = row.capture?.events;
  const items = [];
  if (!Array.isArray(events)) return items;
  const expected = row.expectations || [];
  const known = new Set();
  for (const rule of expected) {
    const key = identity(rule.event);
    known.add(key);
    const matches = events.filter(event => identity(event) === key);
    const event = label(rule.meaning, name(rule.event));
    items.push({ subject: event, wanted: rule.count + ' 次', seen: matches.length + ' 次',
      differs: matches.length !== rule.count, kind: 'count' });
    if (!rule.count || !matches.length) continue;
    for (const [field, wanted] of Object.entries(rule.fields || {})) {
      const info = rule.displayFields?.[field];
      const unit = label(info?.unit, '');
      const seen = [...new Set(matches.map(match => valueText(match.fields?.[field], unit)))];
      const differs = matches.some(match => !isDeepStrictEqual(match.fields?.[field], wanted));
      items.push({ subject: label(info?.label, field), wanted: valueText(wanted, unit),
        seen: seen.join('、'), differs, kind: 'field', highlight: !!info?.unit });
    }
  }
  const unexpected = new Map();
  for (const event of events) {
    if (!known.has(identity(event))) unexpected.set(name(event), (unexpected.get(name(event)) || 0) + 1);
  }
  for (const [subject, count] of unexpected) items.push({ subject, wanted: '0 次', seen: count + ' 次', differs: true, kind: 'count' });
  if (Array.isArray(row.sequence)) {
    const sequenceText = (event, fields) => [name(event), ...fields.map(([field, value]) => field + ' ' + valueText(value))].join(' · ');
    row.sequence.forEach((step, index) => {
      const actual = events[index];
      const wanted = Object.entries(step.fields || {});
      const observed = wanted.map(([field]) => [field, actual?.fields?.[field]]);
      items.push({ subject: '事件顺序 ' + (index + 1), wanted: sequenceText(step.event, wanted),
        seen: actual ? sequenceText(actual, observed) : '未记录',
        differs: !actual || identity(actual) !== identity(step.event) || !isDeepStrictEqual(wanted, observed), kind: 'sequence' });
    });
  }
  return items;
}

function assess(row) {
  const items = compare(row);
  const differences = items.filter(item => item.differs);
  const unavailable = !Array.isArray(row.capture?.events) || !!row.cleanupError ||
    (row.exitCode !== undefined && row.exitCode !== 0) || ['DRIVER_FAILED','DRIVER_TIMEOUT'].includes(row.error?.code);
  const action = label(row.action, row.id);
  if (unavailable) return { action, items, rank: 1, verdict: '待确认',
    note: row.error?.code === 'DRIVER_TIMEOUT' ? '测试超时，缺少完整的执行结果。' : '本次测试未取得完整的执行结果。' };
  if (differences.length) {
    const first = differences[0];
    return { action, items, rank: 0, verdict: '不符合预期',
      note: first.subject + '应为 ' + first.wanted + '，实际为 ' + first.seen + '。' +
        (differences.length > 1 ? '另有 ' + (differences.length - 1) + ' 处差异。' : '') };
  }
  if (row.status !== 'PASS') {
    const reason = { FIELD_TYPE: '参数类型有误', REQUIRED_FIELD: '缺少必填参数', UNDECLARED_FIELD: '多报了未定义的参数',
      SCHEMA_URI: '事件定义不符', SCHEMA_VERSION: '埋点版本不符', CONTEXT_FIELD: '公共参数值有误',
      CONTEXT_MISSING: '公共信息缺失或重复' }[row.error?.code];
    return { action, items, rank: reason ? 0 : 1, verdict: reason ? '不符合预期' : '待确认', note: reason || '本次检查未完成。' };
  }
  const main = items.filter(item => (item.kind === 'count' && item.seen !== '0 次') || item.highlight);
  return { action, items, rank: 2, verdict: '符合预期', note: main.length
    ? main.map(item => item.subject + ' ' + item.seen).join('，') + '。' : '预期的事件均未触发。' };
}

function card(result, row, index) {
  const rows = [...result.items].sort((a,b) => Number(b.differs) - Number(a.differs)).map(item =>
    '<tr' + (item.differs ? ' class="diff"' : '') + '><th scope="row">' + escape(item.subject) +
    '</th><td>' + escape(item.wanted) + '</td><td>' + escape(item.seen) + (item.differs ? ' <small>有差异</small>' : '') + '</td></tr>').join('');
  return '<section id="case-' + index + '"><div class="meta"><strong class="s' + result.rank + '">' + result.verdict +
    '</strong><span>' + (row.purpose === 'regression' ? '历史埋点回归' : '新增埋点') + ' · ' + escape(row.platform) +
    '</span></div><h2>' + escape(result.action) + '</h2><p>' + escape(result.note) + '</p>' +
    (rows ? '<details><summary>逐项对照</summary><table><thead><tr><th>核对项</th><th>预期行为</th><th>实际记录</th></tr></thead><tbody>' + rows + '</tbody></table></details>' : '') + '</section>';
}

function behaviorView(report) {
  const cases = report.scenarios.map(row => ({ row, result: assess(row) })).sort((a,b) => a.result.rank - b.result.rank);
  const counts = ['不符合预期','待确认','符合预期'].map((title,rank) => ({title, count:cases.filter(c => c.result.rank === rank).length}));
  const headline = { RUNNING:'正在检查', SKIP:'本次无埋点变更', PASS:'已检查的行为均符合预期',
    FAIL:counts[0].count ? '发现行为差异' : '本次结果待确认' }[report.status] || '本次结果待确认';
  const total = counts.filter(c => c.count).map(c => c.count + ' 项' + c.title).join('，');
  return '<header><div class="meta">埋点行为核对 · ' + (report.ci ? '候选 CI' : '本地测试') + ' · 版本 ' + escape(report.version) + '</div><h1>' +
    headline + '</h1><p>' + escape(total || (report.impact?.status === 'SKIP' ? '已核对候选变更范围。' : report.reason) || (report.error ? '场景配置或执行条件有误。' : '')) + '</p>' + provenance(report) + '</header>' +
    cases.map(({row,result},index) => card(result,row,index)).join('');
}

module.exports = { behaviorView };

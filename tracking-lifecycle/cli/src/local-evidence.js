'use strict';
const fs = require('node:fs');
const path = require('node:path');
const { behaviorView } = require('./local-behavior-view');

// Keep the inputs used by check-local-evidence. Driver logs stay in the command output.
function evidenceForReview(report) {
  const { schemaVersion, kind, version, status, finishedAt, application, applicationId, host, groups, error, ci, impact, reason, platformStatus, stagingStatus } = report;
  const scenarios = report.scenarios.map(({ id, purpose, platform, status, exitCode, action, expectations, sequence, capture, error, cleanupError }) =>
    ({ id, purpose, platform, status, exitCode, action, expectations, sequence, capture, error, cleanupError }));
  return { schemaVersion, kind, version, status, finishedAt, application, applicationId, host, groups, scenarios, error, ci, impact, reason, platformStatus, stagingStatus };
}

const style = `
:root{color-scheme:light;font-family:-apple-system,BlinkMacSystemFont,"Helvetica Neue","PingFang SC",sans-serif;color:#1d1d1f;background:#f5f5f7}
*{box-sizing:border-box}body{margin:0;-webkit-font-smoothing:antialiased}
main{max-width:940px;margin:0 auto;padding:clamp(28px,7vw,80px) clamp(16px,4vw,42px) 64px}
header{padding:0 4px 28px}header .meta{font-size:13px;color:#52525b;font-weight:550}
h1{font-size:clamp(30px,5vw,48px);letter-spacing:-.04em;line-height:1.16;margin:14px 0 10px}
header p{color:#57575e;font-size:17px;margin:0}
section{margin:12px 0;padding:clamp(18px,3vw,30px);background:white;border:1px solid #e1e1e6;border-radius:22px}
.meta{display:flex;align-items:center;gap:8px;flex-wrap:wrap;color:#62626a;font-size:13px}
.meta strong{border-radius:100px;padding:4px 10px;font-size:12px}
.s0{color:#942c1b;background:#fff0eb}.s1{color:#77510a;background:#fff6db}.s2{color:#216044;background:#edf7f1}
section h2{font-size:clamp(18px,2.4vw,22px);line-height:1.4;letter-spacing:-.02em;margin:15px 0 5px}
section p{font-size:16px;line-height:1.55;margin:0;color:#3d3d44}
details{margin-top:16px}summary{color:#005cb7;font-size:14px;cursor:pointer;width:fit-content}summary:focus-visible{outline:2px solid #005cb7;outline-offset:3px}
table{border-collapse:collapse;width:100%;table-layout:fixed;font-size:14px;margin-top:12px}
th,td{text-align:left;vertical-align:top;padding:10px 6px;border-bottom:1px solid #e6e6eb;overflow-wrap:anywhere}
thead th{font-weight:500;color:#61616a}.diff{background:#fff6f2}.diff small{color:#942c1b}
@media print{body,section{background:white}main{max-width:none;padding:0}section{break-inside:avoid}}
`;
function writeLocalEvidence(report, dir) {
  fs.mkdirSync(dir, { recursive: true });
  const machine = JSON.stringify(evidenceForReview(report)).replace(/</g, '\\u003c');
  const html = `<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>埋点行为核对 · ${report.version}</title><style>${style}</style></head><body><main>${behaviorView(report)}</main><script type="application/json" id="tracking-evidence">${machine}</script></body></html>`;
  if (!report.ci) {
    // Preserve the existing local JSON consumer. The CI job publishes the HTML only.
    fs.writeFileSync(path.join(dir, `${report.report}.json`), JSON.stringify(report, null, 2) + '\n');
  }
  const file = path.join(dir, `${report.report}.html`);
  const temporary = `${file}.${process.pid}.tmp`;
  fs.writeFileSync(temporary, html);
  fs.renameSync(temporary, file);
}
module.exports = { writeLocalEvidence };

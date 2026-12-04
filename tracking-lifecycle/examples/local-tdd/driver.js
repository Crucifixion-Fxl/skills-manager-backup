'use strict';
const fs = require('node:fs');
const path = require('node:path');
const { runScenario } = require('./src/scenario');
const { version } = require('./src/probe');

(async () => {
  if (!process.env.TRACKING_CAPTURE_PATH) throw new Error('Run this driver through events-tdd run-local');
  if (process.env.TRACKING_SCHEMA_VERSION !== version) throw new Error('Driver schema version differs from runner');
  const id = process.env.TRACKING_SCENARIO_ID;
  if (!['new-ready', 'regression-leave', 'regression-reentry'].includes(id)) throw new Error(`Unknown business scenario: ${id}`);
  let capture;
  if (process.argv[2] === 'micro') {
    const { sendAndRead } = require('./src/micro');
    const result = await sendAndRead({
      endpoint: process.env.TRACKING_MICRO_ENDPOINT,
      produce: send => runScenario({ transport: send }, id), expectedGood: id === 'regression-reentry' ? 2 : 1,
      save: raw => {
        fs.mkdirSync(path.join(__dirname, 'evidence'), { recursive: true });
        fs.writeFileSync(path.join(__dirname, 'evidence', `micro-${id}.json`), JSON.stringify(raw, null, 2) + '\n');
      }
    });
    capture = result.capture; // Formal checker receives server records, not in-memory emission expectations.
  } else {
    capture = await runScenario({}, id);
  }
  fs.writeFileSync(process.env.TRACKING_CAPTURE_PATH, JSON.stringify(capture, null, 2) + '\n');
})().catch(error => { console.error(error.stack || error); process.exitCode = 1; });

'use strict';
const test = require('node:test');
const assert = require('node:assert/strict');
const { PlaybackSession } = require(process.env.SESSION_MODULE || '../src/session');
const { TrackingProbe } = require('../src/probe');
const { runScenario } = require('../src/scenario');

function setup() {
  let time = 0;
  const events = [];
  const session = new PlaybackSession({ clock: () => time, emit: (name, fields) => events.push({ name, fields }) });
  return { session, events, tick: value => { time = value; } };
}
test('repeated ready and leave callbacks emit each event once with measured time', () => {
  const { session, events, tick } = setup();
  session.enter('visit-1'); tick(120); session.initialized(); session.initialized();
  tick(950); session.leave(); session.leave();
  assert.deepEqual(events, [
    { name: 'kbtv_video_first_frame', fields: { playback_attempt_id: 'visit-1', initialize_elapsed_ms: 120 } },
    { name: 'kbtv_video_leave', fields: { playback_attempt_id: 'visit-1', visible_elapsed_ms: 950 } }
  ]);
});
test('leaving before ready ignores a late initialization callback', () => {
  const { session, events, tick } = setup();
  session.enter('visit-1'); tick(40); session.leave(); session.initialized();
  assert.deepEqual(events, [{ name: 'kbtv_video_leave', fields: { playback_attempt_id: 'visit-1', visible_elapsed_ms: 40 } }]);
});
test('new visit resets duplicate guard and time origin', () => {
  const { session, events, tick } = setup();
  session.enter('visit-1'); tick(50); session.initialized(); session.leave();
  tick(1000); session.enter('visit-2'); tick(1080); session.initialized();
  assert.equal(events.length, 3);
  assert.deepEqual(events[2].fields, { playback_attempt_id: 'visit-2', initialize_elapsed_ms: 80 });
});
test('business scenario produces two final events independently of the YAML expectations', async () => {
  const capture = await runScenario();
  assert.equal(capture.events.length, 2);
  assert.equal(capture.events[0].schemaUri, 'iglu:com.tracking_lab/kbtv_video_first_frame/jsonschema/1-0-0');
});
test('finish waits for asynchronous field processing', async () => {
  let release;
  const gate = new Promise(resolve => { release = resolve; });
  const probe = new TrackingProbe({ processFields: async fields => { await gate; return fields; } });
  probe.track('kbtv_video_first_frame', { playback_attempt_id: 'visit-1', initialize_elapsed_ms: 120 });
  let finished = false;
  const result = probe.finish().then(c => { finished = true; return c; });
  await Promise.resolve(); assert.equal(finished, false);
  release(); assert.equal((await result).events.length, 1);
  assert.throws(() => probe.track('late', {}), /CAPTURE_CLOSED/);
});
test('field processing failure cannot become a successful empty capture', async () => {
  const probe = new TrackingProbe({ processFields: async () => { throw new Error('PII_FAILED'); } });
  probe.track('kbtv_video_first_frame', {});
  await assert.rejects(probe.finish(), error => error.errors?.[0].message === 'PII_FAILED');
});
test('transport failure retains observed event and fails the scenario', async () => {
  const probe = new TrackingProbe({ transport: async () => { throw new Error('SEND_FAILED'); } });
  probe.track('kbtv_video_first_frame', {});
  await assert.rejects(probe.finish(), error => error.errors?.[0].message === 'SEND_FAILED');
  assert.equal(probe.rows.length, 1);
});
test('never-completed processing times out', async () => {
  const probe = new TrackingProbe({ processFields: () => new Promise(() => {}) });
  probe.track('kbtv_video_first_frame', {});
  await assert.rejects(probe.finish(20), /CAPTURE_TIMEOUT/);
});

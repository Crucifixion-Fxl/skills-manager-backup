'use strict';
const assert = require('node:assert/strict');
const { setTimeout: delay } = require('node:timers/promises');
const { newTracker, buildSelfDescribingEvent } = require('@snowplow/node-tracker');

function localEndpoint(value) {
  const url = new URL(value);
  if (url.protocol !== 'http:' || url.hostname !== '127.0.0.1' || !url.port || url.pathname !== '/' || url.username || url.password) {
    throw new Error('This example only accepts an explicitly assigned loopback Micro port');
  }
  return url.origin;
}
async function api(endpoint, route) {
  const response = await fetch(localEndpoint(endpoint) + route, { signal: AbortSignal.timeout(3000) });
  if (!response.ok) throw new Error(`Micro ${route}: HTTP ${response.status}`);
  return response.json();
}
async function waitFor(check, timeoutMs = 30000) {
  const end = Date.now() + timeoutMs;
  let last;
  while (Date.now() < end) {
    try { const value = await check(); if (value) return value; } catch (error) { last = error; }
    await delay(100);
  }
  throw new Error(`MICRO_TIMEOUT: ${last?.message || 'expected events not received'}`);
}
function decodeGood(good) {
  return { events: good.map(row => {
    const p = row.rawEvent.parameters;
    const event = JSON.parse(p.ue_pr || Buffer.from(p.ue_px, 'base64').toString()).data;
    const contexts = JSON.parse(p.co || Buffer.from(p.cx, 'base64').toString()).data;
    const name = event.schema.split('/')[1];
    return { type: 'SELF_DEFINE', trackerType: 'BASE', spm: [name], eventName: name,
      schemaVersion: event.schema.split('/').at(-1), schemaUri: event.schema, fields: event.data, contexts };
  }) };
}
async function sendAndRead({ endpoint, produce, expectedGood, expectedBad = 0, errorPattern, save }) {
  endpoint = localEndpoint(endpoint);
  const before = await api(endpoint, '/micro/all');
  const ids = [];
  const requests = [];
  const tracker = newTracker({ namespace: 'tracking-local-tdd', appId: 'tracking_lab', encodeBase64: false }, {
    endpoint, bufferSize: 1, eventMethod: 'post', connectionTimeout: 5000, retryFailedRequests: false,
    onRequestSuccess: (_data, response) => requests.push({ status: response.status }),
    onRequestFailure: data => requests.push({ failure: String(data.message || 'request failed') })
  });
  let observed;
  try {
    const send = row => {
      const payload = tracker.track(buildSelfDescribingEvent({ event: { schema: row.schemaUri, data: row.fields } }), row.contexts);
      assert.ok(payload?.eid, 'Real SDK must return an event ID'); ids.push(payload.eid);
    };
    observed = await produce(send);
    await tracker.flush();
    const after = await waitFor(async () => {
      const value = await api(endpoint, '/micro/all');
      return value.total >= before.total + ids.length ? value : null;
    });
    const allGood = await api(endpoint, '/micro/good');
    const allBad = await api(endpoint, '/micro/bad');
    const good = allGood.filter(row => ids.includes(row.rawEvent?.parameters?.eid));
    const bad = allBad.filter(row => ids.some(id => JSON.stringify(row).includes(id)));
    const delta = { total: after.total - before.total, good: after.good - before.good, bad: after.bad - before.bad };
    const raw = { before, after, delta, ids, requests, observed, good, bad };
    save(raw); // Keep actual server records even if a subsequent assertion fails.
    assert.equal(ids.length, expectedGood + expectedBad, 'SDK emission count');
    assert.deepEqual(delta, { total: expectedGood + expectedBad, good: expectedGood, bad: expectedBad });
    assert.ok(requests.length > 0 && requests.every(r => r.status >= 200 && r.status < 300), 'SDK HTTP completion');
    assert.equal(good.length, expectedGood, 'Current SDK event IDs must be present in Micro good');
    assert.equal(bad.length, expectedBad, 'Current SDK event IDs must be present in Micro bad');
    if (errorPattern) assert.match(JSON.stringify(bad), errorPattern, 'Expected schema validation error');
    return { capture: decodeGood(good), delta };
  } catch (error) {
    // Polling and transport failures should still leave their raw observations available.
    save({ error: error.stack, ids, requests, observed,
      all: await api(endpoint, '/micro/all').catch(e => ({ error: e.message })),
      good: await api(endpoint, '/micro/good').catch(e => ({ error: e.message })),
      bad: await api(endpoint, '/micro/bad').catch(e => ({ error: e.message })) });
    throw error;
  } finally { tracker.deactivate(); }
}
module.exports = { api, waitFor, sendAndRead, decodeGood };

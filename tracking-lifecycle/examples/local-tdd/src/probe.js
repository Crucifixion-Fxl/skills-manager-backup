'use strict';
const version = '1-0-0';
const uri = name => `iglu:com.tracking_lab/${name}/jsonschema/${version}`;

class TrackingProbe {
  constructor({ processFields = async fields => fields, transport = async () => {} } = {}) {
    this.processFields = processFields; this.transport = transport;
    this.rows = []; this.pending = []; this.errors = []; this.closed = false;
  }
  track(name, fields) {
    if (this.closed) throw new Error('CAPTURE_CLOSED');
    // Register work immediately, before the first async callback can run.
    const work = Promise.resolve().then(async () => {
      const processed = await this.processFields(structuredClone(fields));
      if (this.closed) return; // A timed-out capture must not accept late results.
      const row = { type: 'SELF_DEFINE', trackerType: 'BASE', spm: [name], eventName: name,
        schemaVersion: version, schemaUri: uri(name), fields: processed,
        contexts: [{ schema: uri('client_context'), data: { platform: 'node-lab', environment: 'local' } }] };
      this.rows.push(row);
      await this.transport(row);
    }).catch(error => { this.errors.push(error); });
    this.pending.push(work);
  }
  async finish(timeoutMs = 2000) {
    // Call only after business actions and their async callbacks have completed.
    let timer;
    try {
      await Promise.race([
        Promise.all(this.pending),
        new Promise((_, reject) => { timer = setTimeout(() => reject(new Error('CAPTURE_TIMEOUT')), timeoutMs); })
      ]);
      if (this.errors.length) throw new AggregateError(this.errors, 'CAPTURE_PROCESSING_FAILED');
      return { events: structuredClone(this.rows) };
    } finally { clearTimeout(timer); this.closed = true; }
  }
}
module.exports = { TrackingProbe, version, uri };

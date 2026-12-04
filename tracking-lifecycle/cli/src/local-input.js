'use strict';
const fs = require('node:fs');
const path = require('node:path');
const { ContractError } = require('./contracts');
const CONTRACT_BYTES = 1024 * 1024;
const EVIDENCE_BYTES = 16 * 1024 * 1024;
const TOTAL_BYTES = 32 * 1024 * 1024;
const fail = (code, message) => { throw new ContractError(code, message); };
const insideRoot = relative => relative && relative !== '..' && !relative.startsWith(`..${path.sep}`) && !path.isAbsolute(relative);

function localInputs(configPath) {
  const configFile = path.resolve(configPath);
  const root = path.dirname(configFile);
  // The caller selects the configuration directory; references cannot leave it.
  const realRoot = fs.realpathSync(root);
  let remaining = TOTAL_BYTES;
  function read(relative, limit) {
    if (typeof relative !== 'string' || !relative || path.isAbsolute(relative)) {
      fail('LOCAL_INPUT_PATH', 'local input references must be relative to the configuration directory');
    }
    const resolved = path.resolve(realRoot, relative);
    const inside = path.relative(realRoot, resolved);
    if (!insideRoot(inside)) {
      fail('LOCAL_INPUT_PATH', 'local input must remain inside the configuration directory');
    }
    let current = realRoot;
    const parts = inside.split(path.sep);
    for (const [index, part] of parts.entries()) {
      current = path.join(current, part);
      const entry = fs.lstatSync(current);
      if (entry.isSymbolicLink()) fail('LOCAL_INPUT_TYPE', 'local inputs cannot use symbolic links');
      if (index < parts.length - 1 ? !entry.isDirectory() : !entry.isFile()) {
        fail('LOCAL_INPUT_TYPE', 'local inputs must be regular files inside directories');
      }
    }
    const flags = fs.constants.O_RDONLY | (fs.constants.O_NOFOLLOW || 0) | (fs.constants.O_NONBLOCK || 0);
    const fd = fs.openSync(resolved, flags);
    try {
      const stat = fs.fstatSync(fd);
      if (!stat.isFile()) fail('LOCAL_INPUT_TYPE', 'local input must be a regular file');
      const maximum = Math.min(limit, remaining);
      if (stat.size > maximum) fail('LOCAL_INPUT_TOO_LARGE', 'local input exceeds its file or total byte limit');
      const buffer = Buffer.allocUnsafe(maximum + 1);
      let total = 0, count;
      // Bound the read itself, including a file that grows after fstat.
      while ((count = fs.readSync(fd, buffer, total, buffer.length - total, null)) > 0) {
        total += count;
        if (total > maximum) fail('LOCAL_INPUT_TOO_LARGE', 'local input exceeds its file or total byte limit');
      }
      remaining -= total;
      return buffer.subarray(0, total).toString('utf8');
    } finally { fs.closeSync(fd); }
  }
  return {
    root,
    config: () => read(path.basename(configFile), CONTRACT_BYTES),
    reference: file => read(file, CONTRACT_BYTES),
    evidence: file => {
      const absolute = path.resolve(file);
      const relative = path.relative(root, absolute);
      // The selected root may have an OS alias, such as /tmp -> /private/tmp.
      return read(insideRoot(relative) ? relative : path.relative(realRoot, absolute), EVIDENCE_BYTES);
    }
  };
}

module.exports = { localInputs, CONTRACT_BYTES, EVIDENCE_BYTES, TOTAL_BYTES };

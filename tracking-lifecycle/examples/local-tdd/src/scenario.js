'use strict';
const { PlaybackSession } = require(process.env.SESSION_MODULE || './session');
const { TrackingProbe } = require('./probe');
async function runScenario(options, id = 'ready-leave') {
  let time = 0;
  const probe = new TrackingProbe(options);
  const player = new PlaybackSession({ clock: () => time, emit: probe.track.bind(probe) });
  player.enter('visit-1');
  if (id === 'regression-reentry') {
    time = 30;
    player.leave();
    time = 40;
    player.enter('visit-2');
    time = 50;
    player.initialized('visit-1');
    time = 160;
    player.initialized('visit-2');
    return probe.finish();
  }
  if (id !== 'regression-leave') { time = 120; player.initialized(); player.initialized(); }
  if (id !== 'new-ready') { time = 950; player.leave(); player.leave(); }
  return probe.finish();
}
module.exports = { runScenario };

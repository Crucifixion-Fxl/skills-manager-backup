'use strict';
// A small KBTV-like business model, not copied from the production player.
class PlaybackSession {
  constructor({ clock, emit }) { this.clock = clock; this.emit = emit; this.active = false; }
  enter(attemptId) {
    this.attemptId = attemptId; this.startedAt = this.clock();
    this.ready = false; this.active = true;
  }
  initialized(attemptId = this.attemptId) {
    if (!this.active || this.ready || this.attemptId !== attemptId) return;
    this.ready = true;
    this.emit('kbtv_video_first_frame', {
      playback_attempt_id: this.attemptId,
      initialize_elapsed_ms: this.clock() - this.startedAt
    });
  }
  leave() {
    if (!this.active) return;
    this.active = false;
    this.emit('kbtv_video_leave', {
      playback_attempt_id: this.attemptId,
      visible_elapsed_ms: this.clock() - this.startedAt
    });
  }
}
module.exports = { PlaybackSession };

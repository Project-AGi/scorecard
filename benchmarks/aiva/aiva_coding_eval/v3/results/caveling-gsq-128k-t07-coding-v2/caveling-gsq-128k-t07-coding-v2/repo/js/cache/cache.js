"use strict";
class Cache {
  constructor(maxSize) {
    this.maxSize = maxSize;
    this.map = new Map(); // key -> {value, expiresAt}; insertion order = recency order
  }
  _isLive(e) {
    return e && (e.expiresAt === Infinity || Date.now() < e.expiresAt);
  }
  _touch(key) {
    const e = this.map.get(key);
    this.map.delete(key);
    this.map.set(key, e);
  }
  set(key, value, ttlMs) {
    const expiresAt = ttlMs ? Date.now() + ttlMs : Infinity;
    if (this.map.has(key)) {
      this.map.delete(key);
      this.map.set(key, { value, expiresAt });
      return;
    }
    if (this.map.size >= this.maxSize) {
      // evict least-recently-used live entry
      for (const k of this.map.keys()) {
        if (this._isLive(this.map.get(k))) { this.map.delete(k); break; }
      }
    }
    this.map.set(key, { value, expiresAt });
  }
  get(key) {
    const e = this.map.get(key);
    if (!e) return undefined;
    if (!this._isLive(e)) { this.map.delete(key); return undefined; }
    this._touch(key);
    return e.value;
  }
  delete(key) { this.map.delete(key); }
  size() {
    let n = 0;
    for (const k of [...this.map.keys()]) {
      if (this._isLive(this.map.get(k))) n++;
      else this.map.delete(k);
    }
    return n;
  }
}
module.exports = { Cache };

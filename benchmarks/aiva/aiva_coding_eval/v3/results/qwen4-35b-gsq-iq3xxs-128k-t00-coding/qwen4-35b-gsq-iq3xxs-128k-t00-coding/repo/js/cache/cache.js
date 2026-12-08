"use strict";
// Cache with TTL + LRU eviction. maxSize = max live entries.
// set(key, value, ttlMs): ttlMs of 0 (or omitted) means never expires.
// Updating an existing key resets its TTL. get() marks the key as
// recently used. When set() would exceed maxSize, evict the
// LEAST-recently-used live entry. size() counts live entries only.
class Cache {
  constructor(maxSize) {
    this.maxSize = maxSize;
    this.map = new Map(); // key -> {value, expiresAt}
  }
  set(key, value, ttlMs) {
    // ttlMs 0 (or omitted) means never expires.
    const expiresAt = ttlMs ? Date.now() + ttlMs : Infinity;
    if (this.map.has(key)) {
      // Updating resets the TTL; re-insert to mark as recently used.
      this.map.delete(key);
    }
    // Evict the least-recently-used live entry if at capacity.
    if (this.map.size >= this.maxSize) {
      for (const [k, e] of this.map) {
        if (this._live(e)) {
          this.map.delete(k);
          break;
        }
      }
    }
    this.map.set(key, { value, expiresAt });
  }
  _live(e) {
    return e.expiresAt === Infinity || e.expiresAt > Date.now();
  }
  get(key) {
    const e = this.map.get(key);
    if (!e) return undefined;
    if (!this._live(e)) {
      this.map.delete(key);
      return undefined;
    }
    // Mark as recently used: re-insert at the end.
    this.map.delete(key);
    this.map.set(key, e);
    return e.value;
  }
  delete(key) { this.map.delete(key); }
  size() {
    let n = 0;
    for (const e of this.map.values()) if (this._live(e)) n++;
    return n;
  }
}
module.exports = { Cache };

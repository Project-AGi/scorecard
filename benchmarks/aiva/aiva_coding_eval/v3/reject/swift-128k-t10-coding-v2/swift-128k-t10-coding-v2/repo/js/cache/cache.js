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
  _live(e) {
    return e.expiresAt === null || Date.now() < e.expiresAt;
  }
  set(key, value, ttlMs = 0) {
    const expiresAt = ttlMs > 0 ? Date.now() + ttlMs : null;
    if (this.map.has(key)) {
      // Updating resets the TTL; re-insert so the key is most-recent.
      this.map.delete(key);
    } else {
      if (this.map.size >= this.maxSize) {
        // Drop expired entries, then evict the LRU live entry.
        this.map.forEach((e, k) => {
          if (!this._live(e)) this.map.delete(k);
        });
        if (this.map.size >= this.maxSize) {
          const oldest = this.map.keys().next().value;
          this.map.delete(oldest);
        }
      }
    }
    this.map.set(key, { value, expiresAt });
  }
  get(key) {
    const e = this.map.get(key);
    if (!e) return undefined;
    if (!this._live(e)) {
      this.map.delete(key);
      return undefined;
    }
    // Mark recently used (move to most-recent position).
    this.map.delete(key);
    this.map.set(key, e);
    return e.value;
  }
  delete(key) { this.map.delete(key); }
  size() {
    let n = 0;
    this.map.forEach((e) => { if (this._live(e)) n++; });
    return n;
  }
}
module.exports = { Cache };

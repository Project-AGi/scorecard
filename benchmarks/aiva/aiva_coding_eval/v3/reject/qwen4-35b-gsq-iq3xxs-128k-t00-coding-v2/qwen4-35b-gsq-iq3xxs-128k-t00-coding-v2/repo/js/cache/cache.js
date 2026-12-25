"use strict";
// Cache with TTL + LRU eviction. maxSize = max live entries.
// set(key, value, ttlMs): ttlMs of 0 (or omitted) means never expires.
// Updating an existing key resets its TTL. get() marks the key as
// recently used. When set() would exceed maxSize, evict the
// LEAST-recently-used live entry. size() counts live entries only.
class Cache {
  constructor(maxSize) {
    this.maxSize = maxSize;
    this.map = new Map(); // key -> {value, expiresAt} (expiresAt null = never)
  }
  _live(e) {
    return e.expiresAt === null || e.expiresAt > Date.now();
  }
  set(key, value, ttlMs) {
    const expiresAt = ttlMs ? Date.now() + ttlMs : null;
    if (this.map.has(key)) {
      // Updating resets the TTL and marks the key recently used.
      this.map.delete(key);
      this.map.set(key, { value, expiresAt });
      return;
    }
    if (this.map.size >= this.maxSize) {
      // Drop expired entries first, then evict the least-recently-used
      // live entry (Map iteration order = insertion/access order).
      for (const k of [...this.map.keys()]) {
        if (!this._live(this.map.get(k))) this.map.delete(k);
      }
      if (this.map.size >= this.maxSize) {
        const lru = this.map.keys().next().value;
        this.map.delete(lru);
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
    // Mark as recently used.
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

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
  _expired(e) {
    return e.expiresAt !== 0 && e.expiresAt <= Date.now();
  }
  set(key, value, ttlMs) {
    // ttlMs of 0 (or omitted) means never expires (expiresAt = 0).
    const expiresAt = ttlMs ? Date.now() + ttlMs : 0;
    if (this.map.has(key)) {
      // Updating resets the TTL and marks the key recently used.
      this.map.delete(key);
      this.map.set(key, { value, expiresAt });
      return;
    }
    // Evict the least-recently-used LIVE entry if at capacity.
    if (this.map.size >= this.maxSize) {
      const first = this.map.keys().next().value;
      this.map.delete(first);
    }
    this.map.set(key, { value, expiresAt });
  }
  get(key) {
    const e = this.map.get(key);
    if (!e) return undefined;
    if (this._expired(e)) {
      this.map.delete(key);
      return undefined;
    }
    // Mark as recently used: move to the end.
    this.map.delete(key);
    this.map.set(key, e);
    return e.value;
  }
  delete(key) { this.map.delete(key); }
  size() {
    // Count live entries only; drop expired ones.
    let n = 0;
    for (const [k, e] of this.map) {
      if (this._expired(e)) this.map.delete(k);
      else n++;
    }
    return n;
  }
}
module.exports = { Cache };
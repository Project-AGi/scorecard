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
  _isExpired(e) {
    return e.expiresAt !== null && Date.now() >= e.expiresAt;
  }
  set(key, value, ttlMs) {
    const expiresAt = ttlMs ? Date.now() + ttlMs : null;
    if (this.map.has(key)) {
      const old = this.map.get(key);
      this.map.delete(key);
      this.map.set(key, { value, expiresAt });
      return;
    }
    if (this.map.size >= this.maxSize) {
      for (const [k, e] of this.map) {
        if (this._isExpired(e)) {
          this.map.delete(k);
          break;
        }
      }
      if (this.map.size >= this.maxSize) {
        const first = this.map.keys().next().value;
        this.map.delete(first);
      }
    }
    this.map.set(key, { value, expiresAt });
  }
  get(key) {
    const e = this.map.get(key);
    if (!e) return undefined;
    if (this._isExpired(e)) {
      this.map.delete(key);
      return undefined;
    }
    this.map.delete(key);
    this.map.set(key, e);
    return e.value;
  }
  delete(key) { this.map.delete(key); }
  size() {
    let n = 0;
    for (const [k, e] of this.map) {
      if (!this._isExpired(e)) n++;
    }
    return n;
  }
}
module.exports = { Cache };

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
  _touch(key) {
    const e = this.map.get(key);
    this.map.delete(key);
    this.map.set(key, e);
  }
  set(key, value, ttlMs) {
    const expiresAt = ttlMs ? Date.now() + ttlMs : Infinity;
    if (this.map.has(key)) {
      this._touch(key);
      this.map.set(key, { value, expiresAt });
      return;
    }
    if (this.map.size >= this.maxSize) {
      const first = this.map.keys().next().value;
      this.map.delete(first);
    }
    this.map.set(key, { value, expiresAt });
  }
  get(key) {
    const e = this.map.get(key);
    if (!e) return undefined;
    if (e.expiresAt !== Infinity && Date.now() >= e.expiresAt) {
      this.map.delete(key);
      return undefined;
    }
    this._touch(key);
    return e.value;
  }
  delete(key) { this.map.delete(key); }
  size() {
    const now = Date.now();
    let count = 0;
    for (const [key, e] of this.map) {
      if (e.expiresAt !== Infinity && now >= e.expiresAt) {
        this.map.delete(key);
      } else {
        count++;
      }
    }
    return count;
  }
}
module.exports = { Cache };

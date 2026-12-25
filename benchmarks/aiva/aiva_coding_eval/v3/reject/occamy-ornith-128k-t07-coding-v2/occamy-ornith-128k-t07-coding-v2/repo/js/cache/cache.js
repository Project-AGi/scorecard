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
    // BUG 1: ttlMs 0 expires immediately (should mean never expires).
    const expiresAt = ttlMs ? Date.now() + ttlMs : Date.now();
    if (this.map.has(key)) {
      // BUG 2: updating keeps the OLD expiry instead of resetting it.
      const old = this.map.get(key);
      this.map.set(key, { value, expiresAt: old.expiresAt });
      return;
    }
    // BUG 3: evicts by INSERTION order (first key), not LRU.
    if (this.map.size >= this.maxSize) {
      const first = this.map.keys().next().value;
      this.map.delete(first);
    }
    this.map.set(key, { value, expiresAt });
  }
  get(key) {
    const e = this.map.get(key);
    if (!e) return undefined;
    // BUG 4: no expiry check -> returns stale values.
    // (Also does not mark the key as recently used for LRU.)
    return e.value;
  }
  delete(key) { this.map.delete(key); }
  size() {
    // BUG 5: counts expired entries.
    return this.map.size;
  }
}
module.exports = { Cache };

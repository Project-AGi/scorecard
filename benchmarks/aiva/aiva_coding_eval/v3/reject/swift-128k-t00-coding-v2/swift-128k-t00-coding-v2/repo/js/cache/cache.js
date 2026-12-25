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
    const expiresAt = ttlMs ? Date.now() + ttlMs : Infinity;
    if (this.map.has(key)) {
      this.map.set(key, { value, expiresAt });
      // Mark as recently used (move to end of Map iteration order).
      this.map.delete(key);
      this.map.set(key, { value, expiresAt });
      return;
    }
    // Evict the least-recently-used live entry.
    if (this.map.size >= this.maxSize) {
      for (const k of this.map.keys()) {
        const e = this.map.get(k);
        if (e.expiresAt !== Infinity && e.expiresAt <= Date.now()) {
          this.map.delete(k);
          break;
        }
      }
      if (this.map.size >= this.maxSize) {
        // Evict the first key in iteration order (least recently used).
        const first = this.map.keys().next().value;
        this.map.delete(first);
      }
    }
    this.map.set(key, { value, expiresAt });
  }
  get(key) {
    const e = this.map.get(key);
    if (!e) return undefined;
    if (e.expiresAt !== Infinity && e.expiresAt <= Date.now()) {
      this.map.delete(key);
      return undefined;
    }
    // Mark as recently used (move to end of Map iteration order).
    this.map.delete(key);
    this.map.set(key, e);
    return e.value;
  }
  delete(key) { this.map.delete(key); }
  size() {
    let n = 0;
    const now = Date.now();
    for (const [k, e] of this.map) {
      if (e.expiresAt === Infinity || e.expiresAt > now) n++;
    }
    return n;
  }
}
module.exports = { Cache };

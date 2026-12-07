"use strict";
// Cache with TTL + LRU eviction. maxSize = max live entries.
// set(key, value, ttlMs): ttlMs of 0 (or omitted) means never expires.
// Updating an existing key resets its TTL. get() marks the key as
// recently used. When set() would exceed maxSize, evict the
// LEAST-recently-used live entry. size() counts live entries only.
class Cache {
  constructor(maxSize) {
    this.maxSize = maxSize;
    this.map = new Map(); // key -> {value, expiresAt} (insertion order = LRU order)
  }
  set(key, value, ttlMs) {
    const now = Date.now();
    const expiresAt = (ttlMs === 0 || ttlMs === undefined)
      ? Infinity
      : now + ttlMs;
    if (this.map.has(key)) {
      // Updating an existing key resets its TTL and marks it recently used.
      this.map.delete(key);
      this.map.set(key, { value, expiresAt });
      return;
    }
    // Evict the LEAST-recently-used live entry when full.
    if (this.map.size >= this.maxSize) {
      for (const [k, v] of this.map) {
        // Skip expired entries; evict the first live one (LRU order).
        if (v.expiresAt === Infinity || now <= v.expiresAt) {
          this.map.delete(k);
          break;
        }
      }
      // If nothing live was found, the map is all expired; the first
      // entry (expired) was already handled above, so just proceed.
    }
    this.map.set(key, { value, expiresAt });
  }
  get(key) {
    const e = this.map.get(key);
    if (!e) return undefined;
    const now = Date.now();
    if (e.expiresAt !== Infinity && now > e.expiresAt) {
      this.map.delete(key);
      return undefined;
    }
    // Mark as recently used (move to end).
    this.map.delete(key);
    this.map.set(key, e);
    return e.value;
  }
  delete(key) { this.map.delete(key); }
  size() {
    const now = Date.now();
    let n = 0;
    for (const [, v] of this.map) {
      if (v.expiresAt === Infinity || now <= v.expiresAt) n++;
    }
    return n;
  }
}
module.exports = { Cache };

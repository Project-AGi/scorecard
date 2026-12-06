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
      // Updating an existing key resets its TTL.
      this.map.set(key, { value, expiresAt });
      return;
    }
    // Evict the least-recently-used entry (first in Map iteration
    // order, since get() re-inserts on access).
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
    // Mark the key as recently used.
    this.map.delete(key);
    this.map.set(key, e);
    return e.value;
  }
  delete(key) { this.map.delete(key); }
  size() {
    // Count live entries only.
    const now = Date.now();
    let n = 0;
    for (const e of this.map.values()) {
      if (e.expiresAt === Infinity || now < e.expiresAt) n++;
    }
    return n;
  }
}
module.exports = { Cache };

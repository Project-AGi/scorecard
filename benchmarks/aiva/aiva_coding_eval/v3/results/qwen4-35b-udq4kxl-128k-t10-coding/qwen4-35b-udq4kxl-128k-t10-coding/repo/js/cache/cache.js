"use strict";
// Cache with TTL + LRU eviction. maxSize = max live entries.
// set(key, value, ttlMs): ttlMs of 0 (or omitted) means never expires.
// Updating an existing key resets its TTL. get() marks the key as
// recently used. When set() would exceed maxSize, evict the
// LEAST-recently-used live entry. size() counts live entries only.
class Cache {
  constructor(maxSize) {
    this.maxSize = maxSize;
    this.map = new Map(); // key -> {value, expiresAt}; expiresAt 0 = never
  }
  set(key, value, ttlMs) {
    // Re-insert so the key becomes most-recently-used.
    if (this.map.has(key)) this.map.delete(key);
    if (this.map.size >= this.maxSize) {
      const first = this.map.keys().next().value;
      this.map.delete(first); // LRU entry (Map keeps insertion order)
    }
    const expiresAt = ttlMs ? Date.now() + ttlMs : 0;
    this.map.set(key, { value, expiresAt });
  }
  get(key) {
    const e = this.map.get(key);
    if (!e) return undefined;
    if (e.expiresAt && Date.now() >= e.expiresAt) {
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
    const now = Date.now();
    let n = 0;
    const dead = [];
    for (const [k, e] of this.map) {
      if (e.expiresAt && now >= e.expiresAt) dead.push(k);
      else n++;
    }
    for (const k of dead) this.map.delete(k);
    return n;
  }
}
module.exports = { Cache };

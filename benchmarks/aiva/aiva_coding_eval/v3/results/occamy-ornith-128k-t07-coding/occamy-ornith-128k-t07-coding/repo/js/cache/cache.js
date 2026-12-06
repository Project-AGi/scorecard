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
    const now = Date.now();
    const expiresAt = (ttlMs == null || ttlMs === 0) ? 0 : now + ttlMs;
    if (this.map.has(key)) {
      const entry = this.map.get(key);
      entry.value = value;
      entry.expiresAt = expiresAt;
      // Move to end (most recently used).
      this.map.delete(key);
      this.map.set(key, entry);
      return;
    }
    if (this.map.size >= this.maxSize) {
      this.evict();
    }
    this.map.set(key, { value, expiresAt });
  }
  get(key) {
    const e = this.map.get(key);
    if (!e) return undefined;
    if (e.expiresAt !== 0 && e.expiresAt < Date.now()) {
      this.map.delete(key);
      return undefined;
    }
    // Mark as most recently used.
    this.map.delete(key);
    this.map.set(key, e);
    return e.value;
  }
  delete(key) { this.map.delete(key); }
  size() {
    let n = 0;
    const now = Date.now();
    for (const e of this.map.values()) {
      if (e.expiresAt === 0 || e.expiresAt >= now) n++;
    }
    return n;
  }
  evict() {
    // Evict the least recently used live entry (front of the map).
    for (const [key, e] of this.map) {
      if (e.expiresAt !== 0 && e.expiresAt < Date.now()) {
        this.map.delete(key);
        return;
      }
    }
    const first = this.map.keys().next().value;
    this.map.delete(first);
  }
}
module.exports = { Cache };

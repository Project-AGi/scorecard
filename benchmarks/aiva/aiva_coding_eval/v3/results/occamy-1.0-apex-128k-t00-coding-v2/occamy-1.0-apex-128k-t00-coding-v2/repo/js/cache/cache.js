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
    // Move key to tail (most recently used) via delete + reinsert.
    const e = this.map.get(key);
    this.map.delete(key);
    this.map.set(key, e);
  }
  set(key, value, ttlMs) {
    const expiresAt = (ttlMs === 0 || ttlMs === undefined)
      ? 0
      : Date.now() + ttlMs;
    if (this.map.has(key)) {
      // Reset TTL on update; keep the (new) expiry.
      this.map.set(key, { value, expiresAt });
      this._touch(key);
      return;
    }
    if (this.map.size >= this.maxSize) {
      // Evict least recently used (the head).
      const head = this.map.keys().next().value;
      this.map.delete(head);
    }
    this.map.set(key, { value, expiresAt });
  }
  get(key) {
    if (!this.map.has(key)) return undefined;
    const e = this.map.get(key);
    if (e.expiresAt !== 0 && Date.now() > e.expiresAt) {
      this.map.delete(key);
      return undefined;
    }
    this._touch(key);
    return e.value;
  }
  delete(key) { this.map.delete(key); }
  size() {
    let n = 0;
    const now = Date.now();
    for (const [key, e] of this.map) {
      if (e.expiresAt === 0 || now < e.expiresAt) n++;
    }
    return n;
  }
}
module.exports = { Cache };

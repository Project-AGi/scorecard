"use strict";
// Cache with TTL + LRU eviction. maxSize = max live entries.
// set(key, value, ttlMs): ttlMs of 0 (or omitted) means never expires.
// Updating an existing key resets its TTL. get() marks the key as
// recently used. When set() would exceed maxSize, evict the
// LEAST-recently-used live entry. size() counts live entries only.
class Cache {
  constructor(maxSize) {
    this.maxSize = maxSize;
    this.map = new Map(); // key -> {value, expiresAt, lastUsed}
  }
  set(key, value, ttlMs) {
    const now = Date.now();
    const expiresAt = (ttlMs === 0 || ttlMs === undefined) ? Infinity : now + ttlMs;
    if (this.map.has(key)) {
      // Update existing key, reset expiry and mark as recently used
      const old = this.map.get(key);
      this.map.set(key, { value, expiresAt, lastUsed: now });
      return;
    }
    // Evict least recently used live entry if at capacity
    while (this.map.size >= this.maxSize) {
      let lruKey = null;
      let lruTime = Infinity;
      for (const [k, entry] of this.map) {
        if (entry.expiresAt > now && entry.lastUsed < lruTime) {
          lruTime = entry.lastUsed;
          lruKey = k;
        }
      }
      if (lruKey !== null) {
        this.map.delete(lruKey);
      } else {
        // All entries expired, remove all expired entries
        for (const [k, entry] of this.map) {
          if (entry.expiresAt <= now) {
            this.map.delete(k);
          }
        }
        // If still at capacity, remove one more (should be a live one)
        if (this.map.size >= this.maxSize) {
          const first = this.map.keys().next().value;
          this.map.delete(first);
        }
      }
    }
    this.map.set(key, { value, expiresAt, lastUsed: now });
  }
  get(key) {
    const e = this.map.get(key);
    if (!e) return undefined;
    const now = Date.now();
    if (e.expiresAt <= now) {
      this.map.delete(key);
      return undefined;
    }
    // Mark as recently used
    e.lastUsed = now;
    return e.value;
  }
  delete(key) { this.map.delete(key); }
  size() {
    const now = Date.now();
    let count = 0;
    for (const entry of this.map.values()) {
      if (entry.expiresAt > now) count++;
    }
    return count;
  }
}
module.exports = { Cache };

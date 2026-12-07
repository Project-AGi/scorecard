"use strict";
// mapOrdered(items, fn, limit): run at most `limit` operations
// concurrently, return results in INPUT order (not completion order).
// retry(fn, n, baseMs): call fn until it succeeds or n attempts are
// used up. Between attempts, wait with EXPONENTIAL backoff using
// setTimeout: baseMs, then 2*baseMs, then 4*baseMs, ...
async function mapOrdered(items, fn, limit) {
  const results = new Array(items.length);
  let next = 0;
  async function worker() {
    while (next < items.length) {
      const i = next++;
      results[i] = await fn(items[i], i);
    }
  }
  const workers = [];
  for (let w = 0; w < Math.min(Math.max(1, limit), items.length); w++) {
    workers.push(worker());
  }
  await Promise.all(workers);
  return results;
}
async function retry(fn, n, baseMs) {
  let last;
  for (let i = 0; i < n; i++) {
    try { return await fn(i); } catch (e) { last = e; }
    if (i < n - 1) await new Promise((r) => setTimeout(r, baseMs * 2 ** i));
  }
  throw last;
}
module.exports = { mapOrdered, retry };

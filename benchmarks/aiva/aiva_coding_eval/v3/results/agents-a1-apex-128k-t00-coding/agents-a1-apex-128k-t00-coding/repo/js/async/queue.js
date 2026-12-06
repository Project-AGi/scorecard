"use strict";
// mapOrdered(items, fn, limit): run at most `limit` operations
// concurrently, return results in INPUT order (not completion order).
// retry(fn, n, baseMs): call fn until it succeeds or n attempts are
// used up. Between attempts, wait with EXPONENTIAL backoff using
// setTimeout: baseMs, then 2*baseMs, then 4*baseMs, ...
async function mapOrdered(items, fn, limit) {
  const results = new Array(items.length);
  const queue = [];
  let index = 0;

  async function worker() {
    while (index < items.length) {
      const i = index++;
      try {
        const r = await fn(items[i], i);
        results[i] = r;
      } catch (e) {
        results[i] = Promise.reject(e);
      }
    }
  }

  // Start up to `limit` workers
  const workers = [];
  for (let w = 0; w < limit; w++) {
    workers.push(worker());
  }

  await Promise.all(workers);
  return results;
}

async function retry(fn, n, baseMs) {
  let last;
  for (let i = 0; i < n; i++) {
    try {
      return await fn();
    } catch (e) {
      last = e;
    }
    if (i < n - 1) {
      await new Promise((r) => setTimeout(r, baseMs * Math.pow(2, i)));
    }
  }
  throw last;
}

module.exports = { mapOrdered, retry };

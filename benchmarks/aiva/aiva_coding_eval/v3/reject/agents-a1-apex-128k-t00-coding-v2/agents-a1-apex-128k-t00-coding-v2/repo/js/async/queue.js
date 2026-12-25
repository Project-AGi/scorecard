"use strict";
// mapOrdered(items, fn, limit): run at most `limit` operations
// concurrently, return results in INPUT order (not completion order).
// retry(fn, n, baseMs): call fn until it succeeds or n attempts are
// used up. Between attempts, wait with EXPONENTIAL backoff using
// setTimeout: baseMs, then 2*baseMs, then 4*baseMs, ...
async function mapOrdered(items, fn, limit) {
  // FIX: respect concurrency limit and return in input order
  const results = new Array(items.length);
  const queue = items.map((item, idx) => ({ item, idx }));

  const worker = async () => {
    while (queue.length > 0) {
      const { item, idx } = queue.shift();
      results[idx] = await fn(item, idx);
    }
  };

  const workers = [];
  for (let i = 0; i < limit; i++) {
    workers.push(worker());
  }
  await Promise.all(workers);
  return results;
}

async function retry(fn, n, baseMs) {
  // FIX: at most n attempts, exponential backoff
  let last;
  for (let i = 0; i < n; i++) {
    try {
      return await fn(i);
    } catch (e) {
      last = e;
    }
    if (i < n - 1) {
      const delay = baseMs * Math.pow(2, i);
      await new Promise((r) => setTimeout(r, delay));
    }
  }
  throw last;
}

module.exports = { mapOrdered, retry };

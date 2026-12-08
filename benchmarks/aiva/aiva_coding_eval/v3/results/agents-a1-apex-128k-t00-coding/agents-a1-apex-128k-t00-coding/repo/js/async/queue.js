"use strict";
// mapOrdered(items, fn, limit): run at most `limit` operations
// concurrently, return results in INPUT order (not completion order).
// retry(fn, n, baseMs): call fn until it succeeds or n attempts are
// used up. Between attempts, wait with EXPONENTIAL backoff using
// setTimeout: baseMs, then 2*baseMs, then 4*baseMs, ...
async function mapOrdered(items, fn, limit) {
  const out = new Array(items.length);
  const pending = new Set();

  for (let i = 0; i < items.length; i++) {
    if (pending.size >= limit) {
      const finished = await Promise.race(pending);
      pending.delete(finished);
    }
    const p = (async () => {
      const r = await fn(items[i], i);
      out[i] = r;
    })();
    pending.add(p);
  }

  await Promise.all(pending);
  return out;
}
async function retry(fn, n, baseMs) {
  let last;
  for (let i = 0; i < n; i++) {
    try {
      return await fn(i);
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

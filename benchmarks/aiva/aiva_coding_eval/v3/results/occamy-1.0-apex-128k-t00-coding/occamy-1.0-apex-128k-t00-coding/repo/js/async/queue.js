"use strict";
// mapOrdered(items, fn, limit): run at most `limit` operations
// concurrently, return results in INPUT order (not completion order).
// retry(fn, n, baseMs): call fn until it succeeds or n attempts are
// used up. Between attempts, wait with EXPONENTIAL backoff using
// setTimeout: baseMs, then 2*baseMs, then 4*baseMs, ...
async function mapOrdered(items, fn, limit) {
  const out = new Array(items.length);
  let nextIndex = 0;
  let pending = 0;
  const run = async (i, it) => {
    try {
      const r = await fn(it, i);
      out[i] = r;
    } finally {
      pending--;
      if (nextIndex < items.length) {
        const j = nextIndex++;
        pending++;
        run(j, items[j]);
      }
    }
  };
  for (let i = 0; i < Math.min(limit, items.length); i++) {
    const j = nextIndex++;
    pending++;
    run(j, items[j]);
  }
  while (pending > 0) {
    await new Promise((r) => setTimeout(r, 0));
  }
  return out;
}
async function retry(fn, n, baseMs) {
  let last;
  for (let i = 0; i < n; i++) {
    try { return await fn(); } catch (e) { last = e; }
    if (i < n - 1) await new Promise((r) => setTimeout(r, baseMs * (1 << i)));
  }
  throw last;
}
module.exports = { mapOrdered, retry };

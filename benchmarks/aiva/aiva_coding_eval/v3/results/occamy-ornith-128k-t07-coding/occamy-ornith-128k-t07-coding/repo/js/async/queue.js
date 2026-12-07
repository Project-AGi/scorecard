"use strict";
// mapOrdered(items, fn, limit): run at most `limit` operations
// concurrently, return results in INPUT order (not completion order).
// retry(fn, n, baseMs): call fn until it succeeds or n attempts are
// used up. Between attempts, wait with EXPONENTIAL backoff using
// setTimeout: baseMs, then 2*baseMs, then 4*baseMs, ...
async function mapOrdered(items, fn, limit) {
  // Run at most `limit` operations concurrently, returning results in
  // INPUT order (not completion order).
  return new Promise((resolve, reject) => {
    const out = new Array(items.length);
    let nextIndex = 0;
    let completed = 0;
    const total = items.length;
    function worker() {
      if (nextIndex >= total) return;
      const i = nextIndex++;
      const it = items[i];
      fn(it, i).then(r => {
        out[i] = r;
        completed++;
        if (completed === total) resolve(out);
        else worker();
      }).catch(reject);
    }
    for (let k = 0; k < Math.min(limit, total); k++) worker();
  });
}
async function retry(fn, n, baseMs) {
  // Call fn until it succeeds or n attempts are used up. Between
  // attempts, wait with exponential backoff: baseMs, 2*baseMs, ...
  let last;
  for (let i = 0; i < n; i++) {
    try { return await fn(i); } catch (e) { last = e; }
    if (i < n - 1) await new Promise((r) => setTimeout(r, baseMs * 2 ** i));
  }
  throw last;
}
module.exports = { mapOrdered, retry };

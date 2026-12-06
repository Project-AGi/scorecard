"use strict";
// mapOrdered(items, fn, limit): run at most `limit` operations
// concurrently, return results in INPUT order (not completion order).
// retry(fn, n, baseMs): call fn until it succeeds or n attempts are
// used up. Between attempts, wait with EXPONENTIAL backoff using
// setTimeout: baseMs, then 2*baseMs, then 4*baseMs, ...
async function mapOrdered(items, fn, limit) {
  const out = new Array(items.length);
  let next = 0;
  let active = 0;
  return new Promise((resolve, reject) => {
    const step = () => {
      if (active === 0 && next >= items.length) {
        resolve(out);
        return;
      }
      while (active < limit && next < items.length) {
        const i = next++;
        active++;
        Promise.resolve(fn(items[i], i)).then(
          (r) => { out[i] = r; active--; step(); },
          (e) => { active--; step(); reject(e); }
        );
      }
    };
    step();
  });
}
async function retry(fn, n, baseMs) {
  let last;
  for (let i = 0; i < n; i++) {
    try { return await fn(i); } catch (e) { last = e; }
    if (i < n - 1) await new Promise((r) => setTimeout(r, baseMs * 2 ** i));
  }
  throw last;
}
module.exports = { mapOrdered, retry }

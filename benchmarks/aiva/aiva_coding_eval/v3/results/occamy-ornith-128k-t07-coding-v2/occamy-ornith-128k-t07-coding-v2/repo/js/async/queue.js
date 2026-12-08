"use strict";
// mapOrdered(items, fn, limit): run at most `limit` operations
// concurrently, return results in INPUT order (not completion order).
// retry(fn, n, baseMs): call fn until it succeeds or n attempts are
// used up. Between attempts, wait with EXPONENTIAL backoff using
// setTimeout: baseMs, then 2*baseMs, then 4*baseMs, ...
async function mapOrdered(items, fn, limit) {
  const out = new Array(items.length);
  let next = 0;
  let completed = 0;
  return new Promise((resolve, reject) => {
    if (items.length === 0) return resolve(out);
    const launch = () => {
      while (next < items.length && (completed + next) < limit) {
        const i = next++;
        (async () => {
          try {
            const r = await fn(items[i], i);
            out[i] = r;
          } catch (e) {
            return reject(e);
          }
          if (++completed === items.length) return resolve(out);
          launch();
        })();
      }
    };
    launch();
  });
}
async function retry(fn, n, baseMs) {
  let last;
  for (let i = 0; i < n; i++) {
    try { return await fn(i); } catch (e) { last = e; }
    await new Promise((r) => setTimeout(r, baseMs * 2 ** i));
  }
  throw last;
}
module.exports = { mapOrdered, retry };
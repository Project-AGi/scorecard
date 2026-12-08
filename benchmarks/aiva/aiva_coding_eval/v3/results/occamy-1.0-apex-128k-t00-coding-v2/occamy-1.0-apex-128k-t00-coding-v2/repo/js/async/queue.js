"use strict";
// mapOrdered(items, fn, limit): run at most `limit` operations
// concurrently, return results in INPUT order (not completion order).
// retry(fn, n, baseMs): call fn until it succeeds or n attempts are
// used up. Between attempts, wait with EXPONENTIAL backoff using
// setTimeout: baseMs, then 2*baseMs, then 4*baseMs, ...
async function mapOrdered(items, fn, limit) {
  const results = new Array(items.length);
  let nextIndex = 0;

  async function runOne(i) {
    const r = await fn(items[i], i);
    results[i] = r;
  }

  // Launch up to `limit` workers; each grabs the next index in order.
  const workers = [];
  for (let w = 0; w < limit; w++) {
    workers.push((async () => {
      while (true) {
        const i = nextIndex++;
        if (i >= items.length) return;
        await runOne(i);
      }
    })());
  }
  await Promise.all(workers);
  return results;
}

async function retry(fn, n, baseMs) {
  let last;
  for (let i = 0; i < n; i++) {
    try { return await fn(i); } catch (e) { last = e; }
    await new Promise((r) => setTimeout(r, baseMs * (1 << i)));
  }
  throw last;
}
module.exports = { mapOrdered, retry };

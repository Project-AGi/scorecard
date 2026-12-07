"use strict";
// mapOrdered(items, fn, limit): run at most `limit` operations
// concurrently, return results in INPUT order (not completion order).
// retry(fn, n, baseMs): call fn until it succeeds or n attempts are
// used up. Between attempts, wait with EXPONENTIAL backoff using
// setTimeout: baseMs, then 2*baseMs, then 4*baseMs, ...
async function mapOrdered(items, fn, limit) {
  // BUG 1: ignores `limit` (runs everything at once) and pushes in
  // COMPLETION order; callers need INPUT order.
  const out = [];
  await Promise.all(items.map(async (it, i) => {
    const r = await fn(it, i);
    out.push(r);
  }));
  return out;
}
async function retry(fn, n, baseMs) {
  // BUG 2: i <= n runs n+1 attempts; contract is at most n.
  // BUG 3: delay is LINEAR (baseMs * i), not exponential.
  let last;
  for (let i = 0; i <= n; i++) {
    try { return await fn(i); } catch (e) { last = e; }
    if (i < n) await new Promise((r) => setTimeout(r, baseMs * i));
  }
  throw last;
}
module.exports = { mapOrdered, retry };

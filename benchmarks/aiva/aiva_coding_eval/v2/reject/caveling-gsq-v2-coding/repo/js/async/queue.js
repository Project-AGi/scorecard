"use strict";
// BUG 1: out.push runs in COMPLETION order; callers need INPUT order.
async function mapOrdered(items, fn) {
  return await Promise.all(items.map(async (it, i) => await fn(it, i)));
}
// BUG 2: i <= n runs n+1 attempts; contract is at most n.
async function retry(fn, n) {
  let last;
  for (let i = 0; i < n; i++) {
    try { return await fn(i); } catch (e) { last = e; }
  }
  throw last;
}
module.exports = { mapOrdered, retry };

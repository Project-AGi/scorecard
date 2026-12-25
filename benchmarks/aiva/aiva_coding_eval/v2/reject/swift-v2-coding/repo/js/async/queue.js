"use strict";
async function mapOrdered(items, fn) {
  const out = new Array(items.length);
  await Promise.all(items.map(async (it, i) => {
    out[i] = await fn(it, i);
  }));
  return out;
}
async function retry(fn, n) {
  let last;
  for (let i = 0; i < n; i++) {
    try { return await fn(i); } catch (e) { last = e; }
  }
  throw last;
}
module.exports = { mapOrdered, retry };

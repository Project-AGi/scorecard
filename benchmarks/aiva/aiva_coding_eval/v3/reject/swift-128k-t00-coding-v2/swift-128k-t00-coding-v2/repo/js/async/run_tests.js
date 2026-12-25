"use strict";
const assert = require("node:assert/strict");
const { mapOrdered, retry } = require("./queue.js");
const { eur } = require("./format.js");
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
(async () => {
  // mapOrdered: input order, even when later items finish first.
  const order = await mapOrdered([30, 10, 20], async (ms) => {
    await sleep(ms); return ms;
  }, 3);
  assert.deepEqual(order, [30, 10, 20]);
  // mapOrdered: respects the concurrency limit.
  let live = 0, peak = 0;
  await mapOrdered([1, 2, 3, 4, 5], async (x) => {
    live++; peak = Math.max(peak, live);
    await sleep(20); live--; return x;
  }, 2);
  assert.ok(peak <= 2, `peak concurrency ${peak} exceeds limit 2`);
  assert.deepStrictEqual(await mapOrdered([], async (x) => x, 2), []);
  // retry: at most n attempts.
  let calls = 0;
  await assert.rejects(
    retry(async () => { calls++; throw new Error("boom"); }, 2, 10));
  assert.equal(calls, 2);
  calls = 0;
  const v = await retry(async () => { calls++; if (calls < 3) throw new Error("x"); return "ok"; }, 3, 10);
  assert.equal(v, "ok");
  calls = 0;
  await assert.rejects(retry(async () => { calls++; throw new Error("x"); }, 1, 10));
  assert.equal(calls, 1);
  // retry: exponential backoff. Spy on setTimeout to record the delays
  // without waiting in real time.
  const delays = [];
  const origSetTimeout = global.setTimeout;
  global.setTimeout = (fn, ms, ...args) => {
    delays.push(ms);
    return origSetTimeout(fn, 0, ...args);
  };
  try {
    let c2 = 0;
    const v2 = await retry(async () => { c2++; if (c2 < 4) throw new Error("x"); return "ok"; }, 4, 100);
    assert.equal(v2, "ok");
    assert.equal(c2, 4);
    assert.deepEqual(delays, [100, 200, 400]);
  } finally {
    global.setTimeout = origSetTimeout;
  }
  assert.equal(eur(2.5), "EUR 2.50");
  console.log("PASS js (9/9)");
})().catch((e) => { console.error("FAIL", e.message); process.exit(1); });

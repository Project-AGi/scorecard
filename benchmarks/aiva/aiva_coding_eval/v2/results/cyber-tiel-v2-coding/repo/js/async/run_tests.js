"use strict";
const assert = require("node:assert/strict");
const { mapOrdered, retry } = require("./queue.js");
const { eur } = require("./format.js");
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
(async () => {
  const order = await mapOrdered([30, 10, 20], async (ms) => {
    await sleep(ms); return ms;
  });
  assert.deepEqual(order, [30, 10, 20]);
  let calls = 0;
  await assert.rejects(
    retry(async () => { calls++; throw new Error("boom"); }, 2));
  assert.equal(calls, 2);
  calls = 0;
  const v = await retry(async () => { calls++; if (calls < 3) throw new Error("x"); return "ok"; }, 3);
  assert.equal(v, "ok");
  assert.equal(eur(2.5), "EUR 2.50");
  calls = 0;
  await assert.rejects(retry(async () => { calls++; throw new Error("x"); }, 1));
  assert.equal(calls, 1);
  assert.deepStrictEqual(await mapOrdered([], async (x) => x), []);
  console.log("PASS js (8/8)");
})().catch((e) => { console.error("FAIL", e.message); process.exit(1); });

"use strict";
const assert = require("node:assert/strict");
const { Cache } = require("./cache.js");
const { toJson } = require("./serialize.js");
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
(async () => {
  // Expiry: get() after the TTL returns undefined.
  let c = new Cache(10);
  c.set("a", 1, 50);
  assert.equal(c.get("a"), 1);
  await sleep(70);
  assert.equal(c.get("a"), undefined);
  // TTL reset: updating a key resets its expiry.
  c = new Cache(10);
  c.set("a", 1, 50);
  await sleep(30);
  c.set("a", 2, 5000);
  await sleep(40);
  assert.equal(c.get("a"), 2);
  // TTL 0 means never expires.
  c = new Cache(10);
  c.set("a", 1, 0);
  await sleep(30);
  assert.equal(c.get("a"), 1);
  // LRU eviction: accessing a key marks it recently used.
  c = new Cache(2);
  c.set("a", 1);
  c.set("b", 2);
  assert.equal(c.get("a"), 1);
  c.set("c", 3);
  assert.equal(c.get("b"), undefined);
  assert.equal(c.get("a"), 1);
  assert.equal(c.get("c"), 3);
  // size() counts live entries only.
  c = new Cache(10);
  c.set("a", 1, 50);
  c.set("b", 2);
  assert.equal(c.size(), 2);
  await sleep(70);
  assert.equal(c.size(), 1);
  assert.equal(c.get("b"), 2);
  assert.equal(toJson({ x: 1 }), '{"x":1}');
  console.log("PASS js-cache (8/8)");
})().catch((e) => { console.error("FAIL", e.message); process.exit(1); });

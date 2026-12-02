"use strict";
// BUG 1: default sort() is lexicographic -> wrong median for [9, 80, 100].
function median(nums) {
  const s = [...nums].sort((a, b) => a - b);
  const m = Math.floor(s.length / 2);
  return s.length % 2 ? s[m] : (s[m - 1] + s[m]) / 2;
}
// BUG 2: prices arrive as strings; + concatenates instead of adding.
function basketTotal(items) {
  return items.reduce((acc, it) => acc + Number(it.price), 0);
}
module.exports = { median, basketTotal };

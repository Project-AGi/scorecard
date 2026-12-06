#include <cassert>
#include <cstdio>
#include <stdexcept>
#include "pool.h"
int main() {
  Pool p(2);
  int h = p.put(7);
  assert(p.get(h) == 7);
  assert(!p.full());
  p.put(8);
  assert(p.full());
  assert(p.size() == 2);
  // Release then get must throw.
  p.release(h);
  bool threw = false;
  try { (void)p.get(h); } catch (const std::runtime_error&) { threw = true; }
  assert(threw);
  // Double-release must throw.
  threw = false;
  try { p.release(h); } catch (const std::runtime_error&) { threw = true; }
  assert(threw);
  // ABA: reuse the slot; the OLD handle must be stale.
  int h2 = p.put(9);
  assert(p.get(h2) == 9);
  threw = false;
  try { (void)p.get(h); } catch (const std::runtime_error&) { threw = true; }
  assert(threw);
  // full() at the cap.
  Pool q(1);
  int hq = q.put(1);
  assert(q.full());
  assert(q.size() == 1);
  (void)hq;
  std::puts("PASS cpp (8/8)");
  return 0;
}

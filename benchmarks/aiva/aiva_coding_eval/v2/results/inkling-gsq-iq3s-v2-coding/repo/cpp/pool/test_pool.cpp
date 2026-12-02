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
  p.release(h);
  bool threw = false;
  try { (void)p.get(h); } catch (const std::runtime_error&) { threw = true; }
  assert(threw);
  Pool q(1);
  int hq = q.put(1);
  assert(q.full());
  assert(q.size() == 1);
  (void)hq;
  std::puts("PASS cpp (7/7)");
  return 0;
}

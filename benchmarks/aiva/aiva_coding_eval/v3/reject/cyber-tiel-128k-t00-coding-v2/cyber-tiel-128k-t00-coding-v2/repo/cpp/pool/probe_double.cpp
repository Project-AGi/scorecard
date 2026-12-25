#include <cstdio>
#include <stdexcept>
#include "pool.h"
int main() {
  Pool p(3);
  int a = p.put(1), b = p.put(2);
  p.release(a);
  bool threw = false;
  try { p.release(a); } catch (const std::runtime_error&) { threw = true; }
  if (!threw) { std::puts("no throw on double-release"); return 1; }
  if (p.get(b) != 2) return 1;
  std::puts("ok");
  return 0;
}

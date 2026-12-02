#include <cassert>
#include <cstdio>
#include "stats.h"
int main() {
  assert(mean({1.0, 2.0}) == 1.5);
  assert(mean({1.0, 2.0, 2.0}) == 5.0 / 3.0);
  assert(range_sum({1.0, 2.0, 3.0, 4.0}, 1, 2) == 5.0);
  assert(range_sum({5.0}, 0, 0) == 5.0);
  assert(mean({10.0}) == 10.0);
  assert(range_sum({1.0, 2.0, 3.0}, 0, 2) == 6.0);
  std::puts("PASS cpp (6/6)");
  return 0;
}

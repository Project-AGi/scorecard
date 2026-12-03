#include "pool.h"
int Pool::put(int v) {
  slots_.push_back(std::make_unique<int>(v));
  return (int)slots_.size() - 1;
}
void Pool::release(int h) { slots_[h].reset(); }
// BUG 1: no check -> reference to freed memory after release().
// Contract: throw std::runtime_error on a dead handle.
int& Pool::get(int h) {
  if (h < 0 || h >= (int)slots_.size() || !slots_[h]) throw std::runtime_error("dead handle");
  return *slots_[h];
}
// BUG 2: > instead of >= -> one past the cap, heap-buffer-overflow.
bool Pool::full() const { return (int)slots_.size() >= cap_; }
int Pool::size() const {
  int n = 0;
  for (const auto& s : slots_) if (s) n++;
  return n;
}

#include "pool.h"
int Pool::put(int v) {
  for (int i = 0; i < (int)slots_.size(); i++) {
    if (!alive_[i]) {
      slots_[i] = std::make_unique<int>(v);
      alive_[i] = true;
      return i * 1000 + gen_[i];
    }
  }
  slots_.push_back(std::make_unique<int>(v));
  gen_.push_back(0);
  alive_.push_back(true);
  return ((int)slots_.size() - 1) * 1000 + 0;
}
void Pool::release(int h) {
  int idx = h / 1000;
  // Validate handle before release
  if (idx >= (int)gen_.size() || !alive_[idx] || gen_[idx] != (h % 1000)) {
    throw std::runtime_error("invalid handle");
  }
  // Bump generation to invalidate stale handles
  gen_[idx]++;
  slots_[idx].reset();
  alive_[idx] = false;
}
// Fixed: validate index, generation, and liveness
int& Pool::get(int h) {
  int idx = h / 1000;
  if (idx >= (int)gen_.size() || !alive_[idx] || gen_[idx] != (h % 1000)) {
    throw std::runtime_error("invalid handle");
  }
  return *slots_[idx];
}
// Fixed: >= cap_
bool Pool::full() const {
  int n = 0;
  for (bool a : alive_) if (a) n++;
  return n >= cap_;
}
int Pool::size() const {
  int n = 0;
  for (bool a : alive_) if (a) n++;
  return n;
}

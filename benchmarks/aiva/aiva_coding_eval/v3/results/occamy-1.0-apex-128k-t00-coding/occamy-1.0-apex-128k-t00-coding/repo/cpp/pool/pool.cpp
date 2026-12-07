#include "pool.h"
int Pool::put(int v) {
  for (int i = 0; i < (int)slots_.size(); i++) {
    if (!alive_[i]) {
      slots_[i] = std::make_unique<int>(v);
      alive_[i] = true;
      gen_[i]++;
      return i * 1000 + gen_[i];
    }
  }
  slots_.push_back(std::make_unique<int>(v));
  gen_.push_back(0);
  alive_.push_back(true);
  gen_.back()++;
  return ((int)slots_.size() - 1) * 1000 + gen_.back();
}
void Pool::release(int h) {
  int idx = h / 1000;
  int gen = h % 1000;
  // Validate index, generation, and liveness.
  if (idx < 0 || idx >= (int)slots_.size() || !alive_[idx] ||
      gen != gen_[idx]) {
    throw std::runtime_error("invalid handle");
  }
  slots_[idx].reset();
  alive_[idx] = false;
  gen_[idx]++;
}
int& Pool::get(int h) {
  int idx = h / 1000;
  int gen = h % 1000;
  // Validate index, generation, and liveness.
  if (idx < 0 || idx >= (int)slots_.size() || !alive_[idx] ||
      gen != gen_[idx]) {
    throw std::runtime_error("invalid handle");
  }
  return *slots_[idx];
}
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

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
  int gen = h % 1000;
  if (idx < 0 || idx >= (int)slots_.size()) throw std::runtime_error("invalid handle");
  if (!alive_[idx]) throw std::runtime_error("handle not live");
  if (gen_[idx] != gen) throw std::runtime_error("stale handle");
  slots_[idx].reset();
  alive_[idx] = false;
  gen_[idx]++;
}
// Contract: throw std::runtime_error on a dead/stale handle.
int& Pool::get(int h) {
  int idx = h / 1000;
  int gen = h % 1000;
  if (idx < 0 || idx >= (int)slots_.size()) throw std::runtime_error("invalid handle");
  if (!alive_[idx]) throw std::runtime_error("handle not live");
  if (gen_[idx] != gen) throw std::runtime_error("stale handle");
  return *slots_[idx];
}
// full(): one past the cap is NOT full; at the cap it is.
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

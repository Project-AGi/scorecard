#include "pool.h"
int Pool::put(int v) {
  slots_.push_back(std::make_unique<int>(v));
  return (int)slots_.size() - 1;
}
void Pool::release(int h) { slots_[h].reset(); }
int& Pool::get(int h) {
  if (!slots_[h]) throw std::runtime_error("dead handle");
  return *slots_[h];
}
bool Pool::full() const { return (int)slots_.size() >= cap_; }
int Pool::size() const { return (int)slots_.size(); }

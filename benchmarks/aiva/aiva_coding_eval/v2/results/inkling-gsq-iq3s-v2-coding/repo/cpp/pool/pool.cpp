#include "pool.h"
int Pool::put(int v) {
  slots_.push_back(std::make_unique<int>(v));
  return (int)slots_.size() - 1;
}
void Pool::release(int h) {
  if (h < 0 || h >= (int)slots_.size() || !slots_[h]) throw std::runtime_error("bad handle");
  slots_[h].reset();
}
// Contract: throw std::runtime_error on a dead handle.
int& Pool::get(int h) {
  if (h < 0 || h >= (int)slots_.size() || !slots_[h]) throw std::runtime_error("dead handle");
  return *slots_[h];
}
// Contract: full when live slots reach the cap.
bool Pool::full() const {
  int live = 0;
  for (const auto& s : slots_) if (s) live++;
  return live >= cap_;
}
int Pool::size() const {
  int live = 0;
  for (const auto& s : slots_) if (s) live++;
  return live;
}

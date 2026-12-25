#pragma once
#include <memory>
#include <stdexcept>
#include <vector>
// Handle encoding: handle = index * 1000 + generation.
// Generation bumps on release, so a stale handle (old
// generation) is invalid after the slot is reused.
// get()/release() must validate index, generation,
// and liveness, and throw std::runtime_error otherwise.
class Pool {
 public:
  explicit Pool(int cap) : cap_(cap) {}
  int put(int v);
  void release(int h);
  int& get(int h);
  bool full() const;
  int size() const;
 private:
  int cap_;
  std::vector<std::unique_ptr<int>> slots_;
  std::vector<int> gen_;
  std::vector<bool> alive_;
};

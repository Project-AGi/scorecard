#pragma once
#include <memory>
#include <stdexcept>
#include <vector>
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
};

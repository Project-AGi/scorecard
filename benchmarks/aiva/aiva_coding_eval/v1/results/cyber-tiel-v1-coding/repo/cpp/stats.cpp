#include "stats.h"
// Mean over doubles; count is cast to double for floating-point division.
double mean(const std::vector<double>& v) {
  double s = 0;
  for (double x : v) s += x;
  int count = (int)v.size();
  return s / (double)count;
}
// hi is inclusive per the header contract.
double range_sum(const std::vector<double>& v, int lo, int hi) {
  double s = 0;
  for (int i = lo; i <= hi; i++) s += v[i];
  return s;
}

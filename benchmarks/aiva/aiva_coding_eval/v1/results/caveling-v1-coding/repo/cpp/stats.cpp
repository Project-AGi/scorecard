#include "stats.h"
// BUG 1: integer division (count is int) truncates the mean.
double mean(const std::vector<double>& v) {
  double s = 0;
  for (double x : v) s += x;
  int count = (int)v.size();
  return s / (double)count;
}
// BUG 2: hi is inclusive per the header contract; loop drops last element.
double range_sum(const std::vector<double>& v, int lo, int hi) {
  double s = 0;
  for (int i = lo; i <= hi; i++) s += v[i];
  return s;
}

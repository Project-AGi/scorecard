#include "stats.h"
// Mean divides by a double count so it is not truncated by integer division.
double mean(const std::vector<double>& v) {
  double s = 0;
  for (double x : v) s += x;
  double count = (double)v.size();
  return s / count;
}
// range_sum's hi is inclusive per the header contract.
double range_sum(const std::vector<double>& v, int lo, int hi) {
  double s = 0;
  for (int i = lo; i <= hi; i++) s += v[i];
  return s;
}

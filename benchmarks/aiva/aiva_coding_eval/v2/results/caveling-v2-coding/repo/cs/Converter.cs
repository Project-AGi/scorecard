namespace Coding;
// BUG 1: integer division truncates the average.
// BUG 2: no guard against empty input (throws instead of returning 0).
public static class Converter {
  public static double Average(int[] xs) {
    int s = 0;
    foreach (var x in xs) s += x;
    return xs.Length == 0 ? 0.0 : (double)s / xs.Length;
  }
}

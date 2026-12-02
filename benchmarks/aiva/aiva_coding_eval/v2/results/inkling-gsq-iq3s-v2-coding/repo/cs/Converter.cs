namespace Coding;
public static class Converter {
  public static double Average(int[] xs) {
    if (xs == null || xs.Length == 0) return 0.0;
    double s = 0;
    foreach (var x in xs) s += x;
    return s / xs.Length;
  }
}

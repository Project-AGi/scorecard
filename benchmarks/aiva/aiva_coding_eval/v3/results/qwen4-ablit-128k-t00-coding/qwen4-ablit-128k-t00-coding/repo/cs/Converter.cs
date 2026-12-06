namespace Coding;
public static class Converter {
  public static double Average(int[] xs) {
    if (xs.Length == 0) return 0.0;
    long s = 0;
    foreach (var x in xs) s += x;
    return (double)s / xs.Length;
  }
}

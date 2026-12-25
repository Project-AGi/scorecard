using System;
using Coding;
int failures = 0;
void Check(string name, double got, double want) {
  if (got != want) { Console.WriteLine($"FAIL {name}: got {got} want {want}"); failures++; }
}
Check("avg-1", Converter.Average(new[]{1, 2}), 1.5);
Check("avg-2", Converter.Average(new[]{10}), 10.0);
Check("avg-empty", Converter.Average(Array.Empty<int>()), 0.0);
Check("avg-3", Converter.Average(new[]{1, 2, 2}), 5.0 / 3.0);
if (failures > 0) return 1;
Console.WriteLine("PASS cs (4/4)");
return 0;

import json

with open("animals.json") as f:
    data = json.load(f)

required = {"common_name", "scientific_name", "family", "habitat",
            "behaviour", "conservation_status", "reference"}

assert len(data) == 3, f"Expected 3 records, got {len(data)}"
for r in data:
    assert set(r.keys()) == required, f"Field mismatch: {set(r.keys())}"

for r in data:
    print(f"{r['common_name']:<10}| {r['scientific_name']:<24}| {r['family']:<12}| {r['conservation_status']}")

print("\nAll 3 records valid with all 7 required fields.")

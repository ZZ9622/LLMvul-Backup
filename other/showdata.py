
#!/usr/bin/env python3
import json

def inspect_dataset(jsonl_path, max_print=10):
    print(f"=== Inspecting dataset: {jsonl_path} ===")
    with open(jsonl_path, "r", encoding="utf-8") as f:
        keys_counter = {}
        lengths = []
        suspicious_samples = []
        
        for i, line in enumerate(f):
            try:
                obj = json.loads(line)
                for key in obj:
                    keys_counter[key] = keys_counter.get(key, 0) + 1

                content = obj.get("func") or obj.get("text") or ""
                lengths.append(len(content))

                if any(s in content.lower() for s in ["<html", "exif:", "rowsperstrip", "<?xml", "content-type"]):
                    suspicious_samples.append((i, content[:200]))

                if i < max_print:
                    print(f"[Sample {i}]")
                    for k, v in obj.items():
                        preview = str(v).replace("\n", " ").replace("\t", " ")
                        print(f"  {k}: {preview[:100]}")
                    print("-" * 40)

            except Exception as e:
                print(f"[ERROR] Failed to parse line {i}: {e}")

    print("\n=== Summary ===")
    print(f"Total samples: {i + 1}")
    print("Field frequencies:")
    for k, v in keys_counter.items():
        print(f"  {k}: {v}")

    if lengths:
        print(f"\nContent lengths: min={min(lengths)}, max={max(lengths)}, avg={sum(lengths)//len(lengths)}")
    print(f"Suspicious samples: {len(suspicious_samples)}")
    if suspicious_samples:
        print("\nExamples of suspicious content:")
        for i, s in suspicious_samples[:5]:
            print(f"[{i}] {s[:150]}...")

# === Example usage ===
if __name__ == "__main__":
    import sys
    if len(sys.argv) < 2:
        print("Usage: python inspect_jsonl_dataset.py <path_to_jsonl>")
    else:
        inspect_dataset(sys.argv[1])

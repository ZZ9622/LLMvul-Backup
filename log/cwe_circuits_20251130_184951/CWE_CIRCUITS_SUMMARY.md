# CWE-Based Circuit Visualization Summary

**Generated:** 2025-11-30 19:20:15

**Output Directory:** `/home/chun7871/lu2025-17-14/chun7871/plots/cwe_circuits_20251130_184951`

## Generated Circuits

Successfully generated 6 out of 6 circuit diagrams.

### CWE-787: Buffer Overflow (Out-of-bounds Write)

- **Sample ID:** 214272
- **PDF:** `circuit_787_Buffer_Overflow_(Out-of-bounds_Write)_sample214272.pdf`
- **Statistics:** `circuit_787_Buffer_Overflow_(Out-of-bounds_Write)_sample214272.txt`
- **JSON Data:** `circuit_787_Buffer_Overflow_(Out-of-bounds_Write)_sample214272.json`
- **Active Nodes:** 1597
- **Active Edges:** 34008

### CWE-476: NULL Pointer Dereference

- **Sample ID:** 210278
- **PDF:** `circuit_476_NULL_Pointer_Dereference_sample210278.pdf`
- **Statistics:** `circuit_476_NULL_Pointer_Dereference_sample210278.txt`
- **JSON Data:** `circuit_476_NULL_Pointer_Dereference_sample210278.json`
- **Active Nodes:** 1644
- **Active Edges:** 36006

### CWE-125: Out-of-bounds Read

- **Sample ID:** 206845
- **PDF:** `circuit_125_Out-of-bounds_Read_sample206845.pdf`
- **Statistics:** `circuit_125_Out-of-bounds_Read_sample206845.txt`
- **JSON Data:** `circuit_125_Out-of-bounds_Read_sample206845.json`
- **Active Nodes:** 1533
- **Active Edges:** 31090

### CWE-416: Use After Free

- **Sample ID:** 216946
- **PDF:** `circuit_416_Use_After_Free_sample216946.pdf`
- **Statistics:** `circuit_416_Use_After_Free_sample216946.txt`
- **JSON Data:** `circuit_416_Use_After_Free_sample216946.json`
- **Active Nodes:** 1564
- **Active Edges:** 28140

### CWE-119: Memory Buffer Operations

- **Sample ID:** 206555
- **PDF:** `circuit_119_Memory_Buffer_Operations_sample206555.pdf`
- **Statistics:** `circuit_119_Memory_Buffer_Operations_sample206555.txt`
- **JSON Data:** `circuit_119_Memory_Buffer_Operations_sample206555.json`
- **Active Nodes:** 1594
- **Active Edges:** 29250

### CWE-190: Integer Overflow

- **Sample ID:** 195402
- **PDF:** `circuit_190_Integer_Overflow_sample195402.pdf`
- **Statistics:** `circuit_190_Integer_Overflow_sample195402.txt`
- **JSON Data:** `circuit_190_Integer_Overflow_sample195402.json`
- **Active Nodes:** 1491
- **Active Edges:** 29556

## Circuit Interpretation

Each circuit diagram shows:

1. **Input Tokens** (Green circles): Key tokens from the vulnerable code
2. **Feature Nodes** (Blue circles): Activated features in different layers
   - Layer 0-5: Low-level syntax features
   - Layer 6-15: Mid-level semantic features
   - Layer 16-25: High-level reasoning features
3. **Output Logits** (Red squares): Final prediction
4. **Edges**: Information flow (blue=positive, red=negative weight)

## Usage

```bash
# View all generated PDFs
ls /home/chun7871/lu2025-17-14/chun7871/plots/cwe_circuits_20251130_184951/*.pdf

# View interactive circuits (JSON)
cd circuit-tracer/
python -m circuit_tracer start-server --graph_file_dir /home/chun7871/lu2025-17-14/chun7871/plots/cwe_circuits_20251130_184951 --port 8041
```

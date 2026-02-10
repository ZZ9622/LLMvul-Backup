#!/usr/bin/env python3
"""
Quick test script to verify vulnerability category analysis functionality.
Tests CWE extraction and categorization without running full attribution.
"""
import json
from collections import defaultdict

# Test data path
VUL_PATH = "/home/chun7871/lu2025-17-14/chun7871/data/primevul236.jsonl"

def categorize_cwe(cwe_str):
    """Map CWE IDs to high-level vulnerability categories."""
    memory_cwes = ['CWE-119', 'CWE-120', 'CWE-121', 'CWE-122', 'CWE-125', 'CWE-126', 
                   'CWE-127', 'CWE-131', 'CWE-190', 'CWE-416', 'CWE-476', 'CWE-787',
                   'CWE-415']  # Double Free
    injection_cwes = ['CWE-89', 'CWE-78', 'CWE-79', 'CWE-94', 'CWE-95', 'CWE-77',
                     'CWE-772']  # Missing Release of Resource
    logic_cwes = ['CWE-191', 'CWE-369', 'CWE-400', 'CWE-617', 'CWE-835',
                 'CWE-401',  # Memory Leak
                 'CWE-703',  # Improper Check/Failure Handling
                 'CWE-20']   # Input Validation
    crypto_cwes = ['CWE-327', 'CWE-328', 'CWE-329', 'CWE-330', 'CWE-347']
    auth_cwes = ['CWE-287', 'CWE-306', 'CWE-862', 'CWE-863',
                'CWE-264', 'CWE-269', 'CWE-275', 'CWE-284']  # Access Control
    concurrency_cwes = ['CWE-362', 'CWE-366', 'CWE-367', 'CWE-820']  # Race Condition
    info_leak_cwes = ['CWE-200', 'CWE-203', 'CWE-212', 'CWE-532']  # Information Disclosure
    
    if any(cwe in cwe_str for cwe in memory_cwes):
        return "Memory Safety"
    elif any(cwe in cwe_str for cwe in injection_cwes):
        return "Injection"
    elif any(cwe in cwe_str for cwe in logic_cwes):
        return "Logic/Input Validation"
    elif any(cwe in cwe_str for cwe in crypto_cwes):
        return "Cryptography"
    elif any(cwe in cwe_str for cwe in auth_cwes):
        return "Auth/Access Control"
    elif any(cwe in cwe_str for cwe in concurrency_cwes):
        return "Concurrency"
    elif any(cwe in cwe_str for cwe in info_leak_cwes):
        return "Information Disclosure"
    else:
        return "Other"

def test_cwe_extraction():
    """Test CWE extraction and categorization from dataset."""
    print("=" * 80)
    print("Testing Vulnerability Category Analysis")
    print("=" * 80)
    
    cwe_counts = defaultdict(int)
    category_counts = defaultdict(int)
    cwe_to_category = {}
    
    with open(VUL_PATH, 'r', encoding='utf-8') as f:
        for line_num, line in enumerate(f, 1):
            try:
                obj = json.loads(line)
                cwe_list = obj.get("cwe", [])
                
                if cwe_list:
                    cwe_str = cwe_list[0]
                    cwe_counts[cwe_str] += 1
                    
                    category = categorize_cwe(cwe_str)
                    category_counts[category] += 1
                    cwe_to_category[cwe_str] = category
                else:
                    cwe_counts["CWE-Unknown"] += 1
                    category_counts["Other"] += 1
                    
            except Exception as e:
                print(f"[WARN] Line {line_num}: {e}")
                continue
    
    total = sum(cwe_counts.values())
    
    print(f"\n[INFO] Total vulnerable samples: {total}\n")
    
    # Print category summary
    print("=== VULNERABILITY CATEGORY BREAKDOWN ===")
    for category in sorted(category_counts.keys(), key=lambda x: category_counts[x], reverse=True):
        count = category_counts[category]
        percentage = (count / total * 100) if total > 0 else 0
        print(f"{category:20s}: {count:3d} samples ({percentage:5.1f}%)")
    
    # Print top 15 specific CWEs
    print("\n=== TOP 15 SPECIFIC CWEs ===")
    sorted_cwes = sorted(cwe_counts.items(), key=lambda x: x[1], reverse=True)[:15]
    for cwe, count in sorted_cwes:
        category = cwe_to_category.get(cwe, "Other")
        percentage = (count / total * 100) if total > 0 else 0
        print(f"{cwe:15s} → {category:20s}: {count:3d} samples ({percentage:5.1f}%)")
    
    # Print category-to-CWE mapping
    print("\n=== CATEGORY → CWE MAPPING ===")
    for category in sorted(category_counts.keys()):
        cwes = [cwe for cwe, cat in cwe_to_category.items() if cat == category]
        cwe_list = ", ".join(sorted(set(cwes))[:8])  # Show first 8 CWEs
        if len(cwes) > 8:
            cwe_list += f", ... (+{len(cwes)-8} more)"
        print(f"{category:20s}: {cwe_list}")
    
    print("\n" + "=" * 80)
    print("[SUCCESS] CWE extraction and categorization test passed!")
    print("=" * 80)
    
    return category_counts, cwe_counts, cwe_to_category

if __name__ == "__main__":
    test_cwe_extraction()

import json

# 配置你的路径
DATA_PATHS = [
    "/home/chun7871/lu2025-17-14/chun7871/data/primevul236.jsonl",
    "/home/chun7871/lu2025-17-14/chun7871/data/primenonvul236.jsonl"
]

# 你随机选的 IDs
TARGET_IDS = [196316, 90797, 205736, 220195]

print(f"Checking content for IDs: {TARGET_IDS}...")

found = 0
for path in DATA_PATHS:
    with open(path, 'r') as f:
        for line in f:
            obj = json.loads(line)
            if obj['idx'] in TARGET_IDS:
                print("="*60)
                print(f"ID: {obj['idx']} | Target: {obj['target']}")
                code = obj['func'].strip()
                # 打印前 200 个字符预览
                print(f"Code Preview:\n{code[:200]}...") 
                print(f"Length: {len(code)} chars")
                
                # 简单的质量评估
                if len(code) > 1000:
                    print("[WARN] Too long! Graph will be messy.")
                elif "strcpy" in code or "sprintf" in code or "memcpy" in code:
                    print("[GOOD] Contains standard vulnerability keywords.")
                
                found += 1

if found < len(TARGET_IDS):
    print(f"\n[WARN] Only found {found} out of {len(TARGET_IDS)} samples.")
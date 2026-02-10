#!/usr/bin/env python3
"""
快速测试 MLP 激活捕获
"""
import sys
import torch
from transformers import AutoTokenizer
from circuit_tracer.replacement_model import ReplacementModel

MODEL_PATH = "/home/chun7871/gemma"
DEVICE = "cuda:0" if torch.cuda.is_available() else "cpu"

# Patching
def patch_model_loading():
    import transformer_lens.loading_from_pretrained as loading
    original = loading.get_official_model_name
    loading.get_official_model_name = (
        lambda model_name: "google/gemma-2-2b"
        if model_name == MODEL_PATH
        else original(model_name)
    )
def patch_model_config_loading():
    import transformer_lens.loading_from_pretrained as loading
    original = loading.get_pretrained_model_config
    def patched(model_name, **kwargs):
        if model_name == MODEL_PATH:
            from transformers import AutoConfig
            return AutoConfig.from_pretrained(model_name, local_files_only=True)
        return original(model_name, **kwargs)
    loading.get_pretrained_model_config = patched
patch_model_loading()
patch_model_config_loading()

print("[INFO] Loading tokenizer...")
tokenizer = AutoTokenizer.from_pretrained(MODEL_PATH, local_files_only=True)

print("[INFO] Loading ReplacementModel...")
rm = ReplacementModel.from_pretrained(
    MODEL_PATH,
    transcoder_set="gemma",
    device=DEVICE,
    torch_dtype=torch.float16 if DEVICE.startswith("cuda") else torch.float32
)
rm.eval()

print("\n[TEST] Model Structure:")
print(f"  Type: {type(rm)}")
print(f"  Has 'blocks': {hasattr(rm, 'blocks')}")

if hasattr(rm, 'blocks'):
    print(f"  Number of blocks: {len(rm.blocks)}")
    print(f"  Block[6] type: {type(rm.blocks[6])}")
    print(f"  Block[6] has 'mlp': {hasattr(rm.blocks[6], 'mlp')}")
    if hasattr(rm.blocks[6], 'mlp'):
        print(f"  Block[6].mlp type: {type(rm.blocks[6].mlp)}")

print("\n[TEST] Running forward pass with cache...")
test_text = "int main() { return 0; }"
test_input = tokenizer(test_text, return_tensors="pt")["input_ids"].to(DEVICE)

with torch.inference_mode():
    _, cache = rm.run_with_cache(test_input, return_type=None)

print(f"\n[TEST] Cache keys (first 30):")
for i, key in enumerate(list(cache.keys())[:30]):
    shape = cache[key].shape if hasattr(cache[key], 'shape') else 'N/A'
    print(f"  {i+1:2d}. {key:40s} shape={shape}")

# Test specific layers
TARGET_LAYERS = [6, 7, 10, 11]
print(f"\n[TEST] Checking MLP outputs for layers {TARGET_LAYERS}:")
for layer in TARGET_LAYERS:
    key = f"blocks.{layer}.hook_mlp_out"
    if key in cache:
        print(f"  ✓ Layer {layer}: {key} found, shape={cache[key].shape}")
    else:
        print(f"  ✗ Layer {layer}: {key} NOT found")
        # Try alternatives
        alt_keys = [
            f"blocks.{layer}.mlp.hook_post",
            f"blocks.{layer}.hook_mlp_in",
        ]
        for alt in alt_keys:
            if alt in cache:
                print(f"    → Found alternative: {alt}, shape={cache[alt].shape}")

print("\n[DONE] Test complete!")


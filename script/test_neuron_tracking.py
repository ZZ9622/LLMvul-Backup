#!/usr/bin/env python3
"""
Quick test to verify neuron tracking works on prime2.py
"""
import sys
sys.path.insert(0, '/home/chun7871/lu2025-17-14/chun7871/script')

import torch
from transformers import AutoTokenizer
from circuit_tracer.replacement_model import ReplacementModel

MODEL_PATH = "/home/chun7871/gemma"
DEVICE = "cuda:0" if torch.cuda.is_available() else "cpu"

print("[TEST] Loading tokenizer...")
tokenizer = AutoTokenizer.from_pretrained(MODEL_PATH, local_files_only=True)
if tokenizer.pad_token is None:
    tokenizer.pad_token = tokenizer.eos_token

print("[TEST] Loading model...")
# Import patching functions from prime2
import prime2
prime2.patch_model_loading()
prime2.patch_model_config_loading()

rm = ReplacementModel.from_pretrained(
    MODEL_PATH,
    transcoder_set="gemma",
    device=DEVICE,
    torch_dtype=torch.float16 if DEVICE.startswith("cuda") else torch.float32
)
rm.eval()

print("[TEST] Checking model structure...")
print(f"  - Model has {len(rm.blocks)} blocks")
print(f"  - Checking layers 6, 7, 10, 11:")
for layer_idx in [6, 7, 10, 11]:
    if layer_idx < len(rm.blocks):
        block = rm.blocks[layer_idx]
        has_mlp = hasattr(block, 'mlp')
        print(f"    Layer {layer_idx}: block exists, has_mlp={has_mlp}")
        if has_mlp:
            print(f"      MLP type: {type(block.mlp)}")
    else:
        print(f"    Layer {layer_idx}: DOES NOT EXIST")

print("\n[TEST] Testing neuron tracker...")
from prime2 import NeuronActivationTracker

tracker = NeuronActivationTracker(target_layers=[6, 7, 10, 11])
tracker.register_hooks(rm)

print(f"\n[TEST] Hooks registered: {len(tracker.hooks)}")

# Run a simple forward pass
print("[TEST] Running test forward pass...")
test_text = "void test() { int x = 0; }"
inputs = tokenizer(test_text, return_tensors="pt").to(DEVICE)

with torch.no_grad():
    outputs = rm.generate(**inputs, max_new_tokens=10, do_sample=False)

print(f"\n[TEST] Checking captured activations:")
for layer in [6, 7, 10, 11]:
    n_acts = len(tracker.activations.get(layer, []))
    if n_acts > 0:
        sample_shape = tracker.activations[layer][0].shape
        print(f"  Layer {layer}: {n_acts} tensors captured, shape={sample_shape}")
    else:
        print(f"  Layer {layer}: NO ACTIVATIONS CAPTURED")

tracker.remove_hooks()
print("\n[TEST] Test complete!")

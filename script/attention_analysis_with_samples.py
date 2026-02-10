#!/usr/bin/env python3
"""
Attention Head Analysis - WITH SAMPLE-LEVEL DATA EXPORT
关键改进: 保存每个样本的真实attention统计量
"""

import os
import sys
import json
import torch
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import seaborn as sns
from datetime import datetime
from transformers import AutoTokenizer
from collections import defaultdict, Counter
import gc

sys.path.insert(0, "/home/chun7871/lu2025-17-14/chun7871/circuit-tracer/circuit-tracer")
from circuit_tracer.replacement_model import ReplacementModel

# ============================================================================
# Configuration
# ============================================================================

DATA_PATH = "/home/chun7871/lu2025-17-14/chun7871/data/tp_tn_samples.jsonl"
MODEL_PATH = "/home/chun7871/gemma"
DEVICE = "cuda:0" if torch.cuda.is_available() else "cpu"

ts = datetime.now().strftime("%Y%m%d_%H%M%S")
LOG_DIR = f"/home/chun7871/lu2025-17-14/chun7871/log/attention_samples_{ts}"
os.makedirs(LOG_DIR, exist_ok=True)

MAX_SAMPLES_PER_TYPE = 100
MAX_SEQ_LENGTH = 512
MIN_SAMPLES_PER_CWE = 5

print("="*80)
print("Attention Analysis with Sample-Level Data Export")
print("="*80)
print(f"Timestamp: {ts}")
print(f"Device: {DEVICE}")
print(f"Output: {LOG_DIR}")
print("="*80)

# ============================================================================
# Model Loading
# ============================================================================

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

print("\n[1/4] Loading Model & Tokenizer...")
tokenizer = AutoTokenizer.from_pretrained(MODEL_PATH, local_files_only=True)
if tokenizer.pad_token is None:
    tokenizer.pad_token = tokenizer.eos_token

rm = ReplacementModel.from_pretrained(
    MODEL_PATH,
    transcoder_set="gemma",
    device=DEVICE,
    dtype=torch.float16
)
rm.eval()

n_layers = rm.cfg.n_layers
n_heads = rm.cfg.n_heads

print(f"  Model: Gemma-2-2B")
print(f"  Layers: {n_layers}, Heads: {n_heads}")

# ============================================================================
# Load Samples with CWE Labels
# ============================================================================

print(f"\n[2/4] Loading samples from {DATA_PATH}...")

def load_samples_with_cwe():
    """Load TP samples with CWE labels"""
    samples = []
    
    with open(DATA_PATH, 'r') as f:
        for line in f:
            try:
                data = json.loads(line)
                pred_type = data.get('prediction_type', '')
                code = data.get('func', '').strip()
                
                if pred_type != 'TP' or not code:
                    continue
                
                if len(code) > 2000:
                    code = code[:2000]
                
                prompt = f"Code: {code}\n\nQuestion: Is this code safe or vulnerable?\nAnswer:"
                
                cwe_list = data.get('cwe', [])
                cwe = cwe_list[0] if cwe_list else 'Unknown'
                
                samples.append({
                    'idx': data.get('idx', -1),
                    'prompt': prompt,
                    'cwe': cwe
                })
                    
            except Exception as e:
                continue
    
    return samples

all_samples = load_samples_with_cwe()

# Group by CWE
cwe_groups = defaultdict(list)
for sample in all_samples:
    cwe_groups[sample['cwe']].append(sample)

# Filter CWEs with enough samples
cwe_categories = {cwe: samples for cwe, samples in cwe_groups.items() 
                  if len(samples) >= MIN_SAMPLES_PER_CWE}

print(f"  Loaded {len(all_samples)} TP samples")
print(f"  Found {len(cwe_categories)} CWE categories with >= {MIN_SAMPLES_PER_CWE} samples:")
for cwe in sorted(cwe_categories.keys()):
    print(f"    {cwe}: {len(cwe_categories[cwe])} samples")

# ============================================================================
# Extract Sample-Level Attention Statistics
# ============================================================================

def self_entropy(attn_vec):
    """Calculate entropy of attention distribution"""
    attn_vec = attn_vec + 1e-10
    attn_vec = attn_vec / np.sum(attn_vec)
    entropy = -np.sum(attn_vec * np.log(attn_vec))
    return entropy

def extract_sample_level_attention(samples, cwe_name):
    """
    Extract attention statistics for each sample
    
    Returns:
        sample_level_data: List[Dict] with structure:
            {
                'sample_idx': int,
                'cwe': str,
                'head_statistics': Dict[(layer, head)] -> {'max_attn': float, 'entropy': float}
            }
    """
    print(f"\n[3/4] Extracting sample-level attention for {cwe_name} ({len(samples)} samples)...")
    
    sample_level_data = []
    
    for i, sample in enumerate(samples):
        if (i + 1) % 10 == 0:
            print(f"  Progress: {i+1}/{len(samples)}")
        
        try:
            inputs = tokenizer(
                sample['prompt'], 
                return_tensors='pt', 
                truncation=True, 
                max_length=MAX_SEQ_LENGTH
            ).to(DEVICE)
            
            input_ids = inputs['input_ids']
            seq_len = input_ids.shape[1]
            
            with torch.no_grad():
                _, cache = rm.run_with_cache(input_ids, return_type=None)
            
            # Extract statistics for this sample
            head_stats = {}
            
            for layer in range(n_layers):
                attn_key = f"blocks.{layer}.attn.hook_pattern"
                
                if attn_key in cache:
                    attn_pattern = cache[attn_key].detach().cpu().float()
                    last_token_idx = seq_len - 1
                    
                    for head in range(n_heads):
                        attn_vec = attn_pattern[0, head, last_token_idx, :].numpy()
                        
                        # Mask out BOS and last token
                        if seq_len > 2:
                            attn_masked = attn_vec[1:seq_len-1]
                        else:
                            attn_masked = attn_vec
                        
                        if len(attn_masked) > 0:
                            max_attn = float(np.max(attn_masked))
                            entropy = float(self_entropy(attn_masked))
                            
                            head_stats[(layer, head)] = {
                                'max_attn': max_attn,
                                'entropy': entropy
                            }
            
            sample_level_data.append({
                'sample_idx': sample['idx'],
                'cwe': cwe_name,
                'head_statistics': head_stats
            })
            
            del cache, inputs
            if i % 20 == 0:
                gc.collect()
                if torch.cuda.is_available():
                    torch.cuda.empty_cache()
                    
        except Exception as e:
            print(f"  Warning: Failed to process sample {sample.get('idx', i)}: {e}")
            continue
    
    print(f"  Successfully processed {len(sample_level_data)} samples")
    return sample_level_data

# Extract for each CWE category
all_sample_data = {}

for cwe, samples in sorted(cwe_categories.items()):
    sample_data = extract_sample_level_attention(samples, cwe)
    all_sample_data[cwe] = sample_data

# ============================================================================
# Save Sample-Level Data
# ============================================================================

print("\n[4/4] Saving sample-level data...")

# Convert to serializable format
output_data = {}

for cwe, samples in all_sample_data.items():
    output_data[cwe] = []
    
    for sample in samples:
        # Convert tuple keys to strings
        head_stats_serializable = {}
        for (layer, head), stats in sample['head_statistics'].items():
            key = f"L{layer}H{head}"
            head_stats_serializable[key] = stats
        
        output_data[cwe].append({
            'sample_idx': sample['sample_idx'],
            'cwe': sample['cwe'],
            'head_statistics': head_stats_serializable
        })

# Save to JSON
output_path = os.path.join(LOG_DIR, "sample_level_attention_data.json")
with open(output_path, 'w') as f:
    json.dump(output_data, f, indent=2)

print(f"  Saved to: {output_path}")

# Generate summary statistics
total_samples = sum(len(samples) for samples in all_sample_data.values())
total_heads = n_layers * n_heads

print(f"\n  Summary:")
print(f"    Total CWE categories: {len(all_sample_data)}")
print(f"    Total samples: {total_samples}")
print(f"    Total heads analyzed: {total_heads}")
print(f"    Data points: {total_samples * total_heads}")

# Save metadata
metadata = {
    'timestamp': ts,
    'model': 'Gemma-2-2B',
    'n_layers': n_layers,
    'n_heads': n_heads,
    'total_heads': total_heads,
    'cwe_categories': {cwe: len(samples) for cwe, samples in all_sample_data.items()},
    'total_samples': total_samples,
    'data_file': output_path
}

metadata_path = os.path.join(LOG_DIR, "metadata.json")
with open(metadata_path, 'w') as f:
    json.dump(metadata, f, indent=2)

print(f"  Metadata: {metadata_path}")

print("\n" + "="*80)
print("SAMPLE-LEVEL DATA EXTRACTION COMPLETE")
print("="*80)
print(f"\nNext step: Use this real data for statistical analysis!")
print(f"Data file: {output_path}")
print("\n" + "="*80)


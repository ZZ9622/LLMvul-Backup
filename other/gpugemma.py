#!/usr/bin/env python3
import torch
import os
import sys

from datetime import datetime

LOG_DIR = "/home/chun7871/lu2025-17-14/chun7871/log"
os.makedirs(LOG_DIR, exist_ok=True)
log_file = os.path.join(LOG_DIR, f"run_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log")

class Tee(object):
    def __init__(self, *files):
        self.files = files
    def write(self, obj):
        for f in self.files:
            f.write(obj)
            f.flush()
    def flush(self):
        for f in self.files:
            f.flush()

log_fp = open(log_file, "w")
sys.stdout = Tee(sys.stdout, log_fp)
sys.stderr = Tee(sys.stderr, log_fp)

print(f"Logging to {log_file}")

# Add circuit-tracer path at the very beginning
sys.path.insert(0, "/home/chun7871/lu2025-17-14/chun7871/circuit-tracer/circuit-tracer")

# Clear offline modes
if 'HF_HUB_OFFLINE' in os.environ:
    del os.environ['HF_HUB_OFFLINE']
if 'TRANSFORMERS_OFFLINE' in os.environ:
    del os.environ['TRANSFORMERS_OFFLINE']

from transformers import AutoTokenizer
from circuit_tracer.replacement_model import ReplacementModel
from circuit_tracer.attribution.attribute import attribute


def patch_model_loading():
    import transformer_lens.loading_from_pretrained as loading
    original_get_official_model_name = loading.get_official_model_name
    
    def bypass_get_official_model_name(model_name):
        if model_name == "/home/chun7871/gemma":
            return "google/gemma-2-2b"
        return original_get_official_model_name(model_name)
    
    loading.get_official_model_name = bypass_get_official_model_name
    return original_get_official_model_name

def patch_model_config_loading():
    import transformer_lens.loading_from_pretrained as loading
    original_get_pretrained_model_config = loading.get_pretrained_model_config
    
    def bypass_get_pretrained_model_config(model_name, **kwargs):
        if model_name == "/home/chun7871/gemma":
            from transformers import AutoConfig
            try:
                config = AutoConfig.from_pretrained(model_name, local_files_only=True)
                return config
            except:
                return original_get_pretrained_model_config("google/gemma-2-2b", **kwargs)
        return original_get_pretrained_model_config(model_name, **kwargs)
    
    loading.get_pretrained_model_config = bypass_get_pretrained_model_config
    return original_get_pretrained_model_config

def main():
    MODEL_PATH = "/home/chun7871/gemma"
    PROMPT = "France's capital city is called"
    
    device = "cuda:0" if torch.cuda.is_available() else "cpu"
    print(f"Device: {device}")
    
    print("Loading local tokenizer...")
    tokenizer = AutoTokenizer.from_pretrained(MODEL_PATH, local_files_only=True)
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token
    print("Local tokenizer loaded")
    
    original_name_func = patch_model_loading()
    original_config_func = patch_model_config_loading()
    
    try:
        print("Creating replacement model...")
        replacement_model = ReplacementModel.from_pretrained(
            MODEL_PATH,
            transcoder_set="gemma",
            device=device,
            torch_dtype=torch.float16 if device.startswith("cuda") else torch.float32
        )
        print("Local model loaded")
        
        if device.startswith("cuda"):
            torch.cuda.empty_cache()
        
        print(f"Analyzing: '{PROMPT}'")
        
        batch_size = 512 if device.startswith("cuda") else 128
        max_features = 2000 if device.startswith("cuda") else 500
        
        graph = attribute(
            prompt=PROMPT,
            model=replacement_model,
            max_n_logits=5,
            batch_size=batch_size,
            max_feature_nodes=max_features,
            verbose=True
        )
        
        print("\nResults:")
        print(f"Input: '{graph.input_string}'")
        print(f"Tokens: {len(graph.input_tokens)}")
        print(f"Features: {len(graph.active_features)}")
        
        print("\nTokens:")
        for i, token in enumerate(graph.input_tokens):
            print(f"  {i}: '{token}'")
        
        print("\nPredictions:")
        for i, (token_id, prob) in enumerate(zip(graph.logit_tokens, graph.logit_probabilities)):
            token_str = tokenizer.decode([token_id])
            print(f"  {i+1}. '{token_str}' ({prob:.3f})")
        
        print("\nTop features:")
        active_features_list = list(graph.active_features)
        for i, feature in enumerate(active_features_list[:10]):
            print(f"  {feature}")
        
        return graph
        
    finally:
        import transformer_lens.loading_from_pretrained as loading
        loading.get_official_model_name = original_name_func
        loading.get_pretrained_model_config = original_config_func

if __name__ == "__main__":
    os.environ['TOKENIZERS_PARALLELISM'] = 'false'
    main()
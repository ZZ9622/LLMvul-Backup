#!/usr/bin/env python3
import torch
import os
import sys
from transformers import AutoTokenizer
from circuit_tracer.replacement_model import ReplacementModel
from circuit_tracer.attribution import attribute

def patch_model_loading():
   """Bypass official model name checking"""
   import transformer_lens.loading_from_pretrained as loading
   
   original_get_official_model_name = loading.get_official_model_name
   
   def bypass_get_official_model_name(model_name):
       if model_name == "/home/chun7871/gemma":
           return "google/gemma-2-2b"
       return original_get_official_model_name(model_name)
   
   loading.get_official_model_name = bypass_get_official_model_name
   return original_get_official_model_name

def patch_model_config_loading():
   """Patch configuration loading"""
   import transformer_lens.loading_from_pretrained as loading
   
   original_get_pretrained_model_config = loading.get_pretrained_model_config
   
   def bypass_get_pretrained_model_config(model_name, **kwargs):
       if model_name == "/home/chun7871/gemma":
           return original_get_pretrained_model_config("google/gemma-2-2b", **kwargs)
       return original_get_pretrained_model_config(model_name, **kwargs)
   
   loading.get_pretrained_model_config = bypass_get_pretrained_model_config
   return original_get_pretrained_model_config

def main():
   MODEL_PATH = "/home/chun7871/gemma"
   PROMPT = "France's capital city is called"
   
   print(f"Loading model: {MODEL_PATH}")
   
   # Load tokenizer
   tokenizer = AutoTokenizer.from_pretrained(MODEL_PATH)
   if tokenizer.pad_token is None:
       tokenizer.pad_token = tokenizer.eos_token
   
   # Apply patches
   original_name_func = patch_model_loading()
   original_config_func = patch_model_config_loading()
   
   try:
       print("Creating ReplacementModel...")
       replacement_model = ReplacementModel.from_pretrained(
           MODEL_PATH,
           transcoder_set="gemma",
           device="cpu"
       )
       print("Replacement model created successfully")
       
       print(f"Analyzing prompt: '{PROMPT}'")
       
       # Compute attribution graph
       graph = attribute(
           prompt=PROMPT,
           model=replacement_model,
           max_n_logits=5,
           batch_size=256,
           max_feature_nodes=1000,
           verbose=True
       )
       
       # Print results
       print("\n" + "="*60)
       print("CIRCUIT-TRACER ATTRIBUTION RESULTS")
       print("="*60)
       print(f"Input: {graph.input_string}")
       print(f"Input tokens: {len(graph.input_tokens)}")
       print(f"Active features: {len(graph.active_features)}")
       print(f"Graph size: {graph.adjacency_matrix.shape}")
       
       print("\nInput tokens:")
       for i, token in enumerate(graph.input_tokens):
           print(f"  {i}: '{token}'")
       
       print("\nTop predicted tokens:")
       for i, (token_id, prob) in enumerate(zip(graph.logit_tokens, graph.logit_probabilities)):
           token_str = tokenizer.decode([token_id])
           print(f"  {i+1}. '{token_str}' (P: {prob:.4f})")
       
       print(f"\nTop active features (first 10):")
       active_features_list = list(graph.active_features)
       for i, feature in enumerate(active_features_list[:10]):
           print(f"  Feature {feature}")
       
       print("\nAdjacency matrix info:")
       print(f"  Shape: {graph.adjacency_matrix.shape}")
       print(f"  Non-zero connections: {torch.count_nonzero(graph.adjacency_matrix)}")
       print(f"  Max connection strength: {torch.max(graph.adjacency_matrix):.6f}")
       print(f"  Min connection strength: {torch.min(graph.adjacency_matrix):.6f}")
       
       return graph
       
   finally:
       # Restore original functions
       import transformer_lens.loading_from_pretrained as loading
       loading.get_official_model_name = original_name_func
       loading.get_pretrained_model_config = original_config_func

if __name__ == "__main__":
   # Set environment variable to avoid tokenizer warnings
   os.environ['TOKENIZERS_PARALLELISM'] = 'false'
   
   result = main()
   print(f"\nAnalysis completed. Graph object: {type(result)}")
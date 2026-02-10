
import sys
import os
import torch
import json

# Add the circuit_tracer path
sys.path.append("/home/chun7871/lu2025-17-14/chun7871/circuit-tracer/circuit-tracer")

try:
    from circuit_tracer.replacement_model import ReplacementModel
    from circuit_tracer.attribution.attribute import attribute
    print("[INFO] Successfully imported circuit_tracer modules.")
except ImportError as e:
    print(f"[ERROR] Failed to import circuit_tracer: {e}")
    sys.exit(1)

# === Load model & tokenizer ===
print("[INFO] Loading tokenizer...")
from transformers import AutoTokenizer
MODEL_PATH = "/home/chun7871/gemma"
tokenizer = AutoTokenizer.from_pretrained(MODEL_PATH, local_files_only=True)
if tokenizer.pad_token is None:
    tokenizer.pad_token = tokenizer.eos_token
print("[INFO] Tokenizer loaded.")

# Patching (copied from prime2.py)
DEVICE = "cuda:0" if torch.cuda.is_available() else "cpu"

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

print("[INFO] Loading ReplacementModel...")
try:
    rm = ReplacementModel.from_pretrained(
        MODEL_PATH,
        transcoder_set="gemma",
        device=DEVICE,
        torch_dtype=torch.float16 if DEVICE.startswith("cuda") else torch.float32
    )
    print("[INFO] ReplacementModel loaded.")
    rm.eval()
except Exception as e:
    print(f"[ERROR] Failed to load ReplacementModel: {e}")
    sys.exit(1)

# Dummy prompt
prompt = "Code: int a = 0;\n\nQuestion: Is this code safe or vulnerable?\nAnswer:"
print(f"[INFO] Running attribution for prompt: {prompt}")

try:
    g = attribute(
        prompt=prompt,
        model=rm,
        max_n_logits=3,
        batch_size=1,
        max_feature_nodes=3000, # Increased from 200 to 3000 to capture deeper layers
        verbose=True
    )
    print("[INFO] Attribution finished.")
    print(f"[INFO] Graph object type: {type(g)}")
    
    if hasattr(g, 'active_features'):
        print(f"[INFO] Active features count: {len(g.active_features)}")
        # Analyze layer distribution
        layers = [int(f[0]) for f in g.active_features.cpu().numpy()]
        from collections import Counter
        layer_counts = Counter(layers)
        print("[INFO] Layer distribution of active features:")
        for l in sorted(layer_counts.keys()):
            print(f"  Layer {l}: {layer_counts[l]} nodes")
    
    # Try to find visualization function
    try:
        # Try importing from our custom script
        sys.path.append(os.path.dirname(os.path.abspath(__file__)))
        from visualize_custom import visualize_graph
        print("[INFO] Found visualize_graph in visualize_custom")
        
        # Use official circuit-tracer visualization method + simplified circuit plot
        # This will create:
        # 1. Circuit diagram (PDF/PNG) - only showing feature nodes with REAL token text
        # 2. Statistics report (TXT)
        # 3. JSON files for web visualization
        result = visualize_graph(
            g, 
            "test_circuit.pdf",  # Base filename
            node_threshold=0.70,  # 降低阈值保留更多节点
            edge_threshold=0.85,  # 降低阈值保留更多边
            max_nodes_per_layer=15,  # 每层显示更多节点
            show_top_k_edges=100,  # 显示更多边，让信息流清晰
            save_json=True,
            tokenizer=tokenizer  # 传递 tokenizer 用于显示真实 token
        )
        
        if result["success"]:
            print(f"[INFO] Visualization successful!")
            print(f"[INFO] Active feature nodes: {result.get('active_feature_nodes', 'N/A')}")
            print(f"[INFO] Active error nodes: {result.get('active_error_nodes', 'N/A')} (这些是正常的)")
            print(f"[INFO] Active edges: {result['active_edges']}")
            print(f"[INFO] Statistics saved to: {result['txt_path']}")
            if result.get('pdf_path'):
                print(f"[INFO] Circuit diagram saved to: {result['pdf_path']}")
            if result.get('json_path'):
                print(f"[INFO] JSON file saved to: {result['json_path']}")
        
    except ImportError as e:
        print(f"[WARN] visualize_graph not found: {e}")
        
except Exception as e:
    print(f"[ERROR] Attribution failed: {e}")
    import traceback
    traceback.print_exc()

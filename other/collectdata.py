#!/usr/bin/env python3
import torch
import os
import sys
import json
from datetime import datetime

LOG_DIR = "/home/chun7871/lu2025-17-14/chun7871/log"
os.makedirs(LOG_DIR, exist_ok=True)
log_file = os.path.join(LOG_DIR, f"comprehensive_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log")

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

# Add circuit-tracer path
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

def format_prompt_optimally(base_prompt):
    """Format prompt using the best discovered format"""
    return f"Question: {base_prompt}\nAnswer:"

def get_comprehensive_test_prompts():
    """Generate comprehensive 160-sample test dataset"""
    
    prompts = {
        'geography': [
            # World Capitals (25 samples)
            "France's capital city is called",
            "Germany's capital is",
            "Japan's capital is",
            "China's capital city is",
            "Italy's capital is",
            "Australia's capital is",
            "Canada's capital city is",
            "Russia's capital is", 
            "Spain's capital city is",
            "The capital of Brazil is",
            "Portugal's capital is",
            "Egypt's capital city is",
            "Thailand's capital is",
            "Argentina's capital is",
            "South Korea's capital is",
            "Turkey's capital city is",
            "Norway's capital is",
            "Greece's capital city is",
            "Poland's capital is",
            "Sweden's capital city is",
            "Netherlands' capital is",
            "Belgium's capital city is",
            "Switzerland's capital is",
            "Austria's capital city is",
            "Denmark's capital is",
            
            # Geographic Features (15 samples)
            "The longest river in the world is",
            "The largest ocean is",
            "The highest mountain is",
            "The largest desert is",
            "The deepest ocean trench is",
            "The largest lake is",
            "The smallest country is",
            "The largest country by area is",
            "The most populated country is",
            "The continent with most countries is",
            "The largest island is",
            "The longest mountain range is",
            "The driest place on Earth is",
            "The coldest continent is",
            "The hottest desert is",
            
            # Locations (10 samples)
            "The Statue of Liberty is located in",
            "The Eiffel Tower is in",
            "Machu Picchu is located in",
            "The Great Wall is in",
            "The Taj Mahal is located in",
            "Stonehenge is in",
            "The Colosseum is located in",
            "Mount Fuji is in",
            "The Sydney Opera House is in",
            "Angkor Wat is located in"
        ],
        
        'science': [
            # Chemistry Elements (20 samples)
            "Water's chemical formula is",
            "Gold's chemical symbol is",
            "Carbon's chemical symbol is",
            "Silver's chemical symbol is",
            "Iron's chemical symbol is",
            "Copper's chemical symbol is",
            "Lead's chemical symbol is",
            "Sodium's chemical symbol is",
            "Potassium's chemical symbol is",
            "Calcium's chemical symbol is",
            "Aluminum's chemical symbol is",
            "Zinc's chemical symbol is",
            "The chemical formula for salt is",
            "The chemical formula for carbon dioxide is",
            "The chemical formula for methane is",
            "The chemical formula for ammonia is",
            "The chemical formula for sulfuric acid is",
            "The chemical formula for glucose is",
            "Helium's chemical symbol is",
            "Neon's chemical symbol is",
            
            # Physics & Astronomy (10 samples)
            "The largest planet is",
            "The smallest planet is",
            "The speed of light is approximately",
            "The force of gravity was discovered by",
            "E=mc² was formulated by",
            "The planet closest to the sun is",
            "The planet with rings is",
            "The red planet is",
            "The hottest planet is",
            "The coldest planet is",
            
            # Biology (10 samples)
            "DNA stands for",
            "The powerhouse of the cell is",
            "Photosynthesis occurs in",
            "The study of life is called",
            "Humans have this many chromosomes",
            "The largest organ in the human body is",
            "Blood is pumped by the",
            "Oxygen is carried by",
            "The basic unit of life is",
            "Evolution was proposed by"
        ],
        
        'history': [
            # US Presidents & Leaders (15 samples)
            "The first president of USA was",
            "The 16th president of USA was",
            "The longest serving US president was",
            "The youngest elected US president was",
            "The first female vice president was",
            "The president during the Civil War was",
            "The president who resigned was",
            "The president during World War II was",
            "The tallest US president was",
            "The shortest US president was",
            "Winston Churchill was the leader of",
            "Napoleon was the emperor of",
            "Adolf Hitler was the leader of",
            "Mao Zedong was the leader of",
            "Nelson Mandela was the president of",
            
            # Inventors & Scientists (15 samples)
            "The inventor of the telephone was",
            "The inventor of the light bulb was",
            "The inventor of the airplane was",
            "The discoverer of penicillin was",
            "The inventor of the printing press was",
            "The inventor of the steam engine was",
            "The inventor of the radio was",
            "The inventor of the television was",
            "The discoverer of America was",
            "The inventor of the computer was",
            "The inventor of the internet was",
            "The discoverer of DNA structure was",
            "The inventor of the vaccine was",
            "The discoverer of gravity was",
            "The inventor of dynamite was"
        ],
        
        'technology': [
            # Company Founders (10 samples)
            "Apple was founded by",
            "Microsoft was founded by", 
            "Google was founded by",
            "Facebook was created by",
            "Amazon was founded by",
            "Tesla was founded by",
            "Netflix was founded by",
            "Twitter was created by",
            "PayPal was founded by",
            "Uber was founded by",
            
            # Technology Inventions (10 samples)
            "The iPhone was created by",
            "The World Wide Web was invented by",
            "The first computer was invented by",
            "Android was developed by",
            "Windows was created by",
            "Linux was developed by",
            "YouTube was founded by",
            "Wikipedia was created by",
            "Bluetooth was developed by",
            "Wi-Fi technology was invented by"
        ],
        
        'general_facts': [
            # Colors & Properties (10 samples)
            "The color of grass is",
            "The color of the sky is",
            "The color of blood is",
            "The color of gold is",
            "The color of snow is",
            "Fire is typically",
            "Ice is typically", 
            "The sun appears",
            "Coal is typically",
            "Copper appears",
            
            # Basic Facts (10 samples)
            "The hardest natural substance is",
            "The most abundant gas in Earth's atmosphere is",
            "The human body is mostly made of",
            "Sound travels fastest through",
            "The boiling point of water is",
            "The freezing point of water is",
            "Diamonds are made of",
            "The speed of sound is approximately",
            "Light travels in",
            "Gravity pulls objects"
        ]
    }
    
    # Flatten and add category labels
    all_prompts = []
    for category, category_prompts in prompts.items():
        for prompt in category_prompts:
            all_prompts.append({
                'prompt': prompt,
                'category': category,
                'expected_samples': len(prompts[category])
            })
    
    return all_prompts

def categorize_prompt(prompt):
    """Categorize prompt by domain"""
    prompt_lower = prompt.lower()
    
    if any(word in prompt_lower for word in ['capital', 'country', 'city', 'located', 'mountain', 'river', 'ocean', 'desert', 'continent']):
        return 'geography'
    elif any(word in prompt_lower for word in ['chemical', 'formula', 'element', 'planet', 'speed of light', 'dna', 'cell', 'photosynthesis']):
        return 'science'
    elif any(word in prompt_lower for word in ['president', 'inventor', 'discoverer', 'founded', 'created', 'leader', 'emperor']):
        return 'history'
    elif any(word in prompt_lower for word in ['founded by', 'created by', 'developed by', 'technology', 'iphone', 'windows', 'android']):
        return 'technology'
    elif any(word in prompt_lower for word in ['color', 'hardest', 'boiling point', 'freezing point', 'made of', 'appears']):
        return 'general_facts'
    else:
        return 'other'

def analyze_single_prompt(prompt_data, replacement_model, tokenizer, prompt_index, total_prompts):
    """Analyze single prompt with progress tracking"""
    
    base_prompt = prompt_data['prompt']
    expected_category = prompt_data['category']
    formatted_prompt = format_prompt_optimally(base_prompt)
    
    print(f"\n{'='*80}")
    print(f"Progress: {prompt_index+1}/{total_prompts}")
    print(f"Category: {expected_category}")
    print(f"Analyzing: '{base_prompt}'")
    print(f"Formatted: '{formatted_prompt}'")
    print('='*80)
    
    try:
        # Use optimal parameters
        graph = attribute(
            prompt=formatted_prompt,
            model=replacement_model,
            max_n_logits=3,
            batch_size=32,
            max_feature_nodes=4000,
            verbose=True
        )
        
        # Extract detailed information
        result = {
            'prompt_index': prompt_index,
            'original_prompt': base_prompt,
            'formatted_prompt': formatted_prompt,
            'expected_category': expected_category,
            'detected_category': categorize_prompt(base_prompt),
            'input_string': graph.input_string,
            'num_tokens': len(graph.input_tokens),
            'num_features': len(graph.active_features),
            'tokens': [tokenizer.decode([token]) for token in graph.input_tokens],
            'predictions': [],
            'top_features': []
        }
        
        # Prediction results
        for i, (token_id, prob) in enumerate(zip(graph.logit_tokens, graph.logit_probabilities)):
            token_str = tokenizer.decode([token_id])
            result['predictions'].append({
                'rank': i + 1,
                'token': token_str,
                'probability': float(prob)
            })
        
        # Top 20 features
        active_features_list = list(graph.active_features)
        for i, feature in enumerate(active_features_list[:20]):
            if hasattr(feature, 'cpu'):
                feature_coords = feature.cpu().tolist()
            else:
                feature_coords = list(feature)
            
            if len(feature_coords) == 3:
                layer, position, feature_id = feature_coords
                
                # Get associated token
                associated_token = "N/A"
                if 0 <= position < len(result['tokens']):
                    associated_token = result['tokens'][position]
                
                result['top_features'].append({
                    'rank': i + 1,
                    'layer': int(layer),
                    'position': int(position), 
                    'feature_id': int(feature_id),
                    'coords': feature_coords,
                    'associated_token': associated_token,
                    'feature_descriptor': f"L{layer}-P{position}-F{feature_id}"
                })
        
        # Print concise results
        print(f"\nResults:")
        print(f"Tokens: {result['num_tokens']}, Features: {result['num_features']}")
        print(f"Predictions:")
        for pred in result['predictions']:
            print(f"  {pred['rank']}. '{pred['token']}' ({pred['probability']:.3f})")
        print(f"Top 5 features: {[f['feature_descriptor'] for f in result['top_features'][:5]]}")
        
        return result
        
    except Exception as e:
        print(f"ERROR analyzing '{base_prompt}': {e}")
        return {
            'prompt_index': prompt_index,
            'original_prompt': base_prompt,
            'formatted_prompt': formatted_prompt,
            'expected_category': expected_category,
            'error': str(e),
            'success': False
        }

def analyze_comprehensive_patterns(all_results):
    """Comprehensive pattern analysis for 160 samples"""
    
    # Separate successful and failed results
    successful = [r for r in all_results if 'error' not in r]
    failed = [r for r in all_results if 'error' in r]
    
    print(f"\n{'='*80}")
    print("COMPREHENSIVE PATTERN ANALYSIS")
    print('='*80)
    print(f"Success rate: {len(successful)}/{len(all_results)} ({len(successful)/len(all_results)*100:.1f}%)")
    
    if failed:
        print(f"Failed prompts: {len(failed)}")
        for fail in failed[:5]:  # Show first 5 failures
            print(f"  - {fail['original_prompt']}: {fail['error'][:50]}...")
    
    # Group by category
    categories = {}
    for result in successful:
        cat = result['expected_category']
        if cat not in categories:
            categories[cat] = []
        categories[cat].append(result)
    
    # Analyze each category
    category_analysis = {}
    for category, results in categories.items():
        confidences = [r['predictions'][0]['probability'] for r in results if r['predictions']]
        feature_counts = [r['num_features'] for r in results]
        
        # Find common features
        all_features = []
        for result in results:
            for feature in result['top_features'][:5]:
                all_features.append(feature['feature_descriptor'])
        
        from collections import Counter
        common_features = Counter(all_features).most_common(10)
        
        # Calculate statistics
        category_analysis[category] = {
            'sample_count': len(results),
            'avg_confidence': sum(confidences) / len(confidences) if confidences else 0,
            'max_confidence': max(confidences) if confidences else 0,
            'min_confidence': min(confidences) if confidences else 0,
            'confidence_std': sum([(c - sum(confidences)/len(confidences))**2 for c in confidences])**0.5 / len(confidences) if len(confidences) > 1 else 0,
            'avg_features': sum(feature_counts) / len(feature_counts) if feature_counts else 0,
            'common_features': common_features,
            'high_confidence_examples': sorted([(r['original_prompt'], r['predictions'][0]['token'] if r['predictions'] else 'N/A', r['predictions'][0]['probability'] if r['predictions'] else 0) for r in results], key=lambda x: x[2], reverse=True)[:3],
            'low_confidence_examples': sorted([(r['original_prompt'], r['predictions'][0]['token'] if r['predictions'] else 'N/A', r['predictions'][0]['probability'] if r['predictions'] else 0) for r in results], key=lambda x: x[2])[:3]
        }
    
    return category_analysis, successful, failed

def save_comprehensive_results(all_results, pattern_analysis, output_file):
    """Save comprehensive results with metadata"""
    
    successful_results, failed_results = pattern_analysis[1], pattern_analysis[2]
    category_analysis = pattern_analysis[0]
    
    comprehensive_data = {
        'metadata': {
            'total_prompts': len(all_results),
            'successful_prompts': len(successful_results),
            'failed_prompts': len(failed_results),
            'success_rate': len(successful_results) / len(all_results),
            'timestamp': datetime.now().strftime('%Y%m%d_%H%M%S'),
            'configuration': {
                'format': 'Question-Answer',
                'parameters': 'Conservative (max_n_logits=3, batch_size=128, max_feature_nodes=500)',
                'excluded_categories': ['math'],
                'model_path': '/home/chun7871/gemma'
            }
        },
        'results': all_results,
        'category_analysis': category_analysis,
        'failed_results': failed_results,
        'sample_distribution': {cat: len(results) for cat, results in category_analysis.items()}
    }
    
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(comprehensive_data, f, indent=2, ensure_ascii=False)
    
    print(f"Comprehensive results saved to {output_file}")
    return comprehensive_data

def main():
    MODEL_PATH = "/home/chun7871/gemma"
    
    # Get comprehensive test prompts
    test_prompts = get_comprehensive_test_prompts()
    
    print(f"{'='*80}")
    print("COMPREHENSIVE CIRCUIT TRACER DATA COLLECTION")
    print('='*80)
    print(f"Total prompts: {len(test_prompts)}")
    print("Sample distribution:")
    
    # Show distribution
    from collections import Counter
    category_counts = Counter([p['category'] for p in test_prompts])
    for category, count in category_counts.items():
        print(f"  - {category}: {count} samples")
    
    device = "cuda:0" if torch.cuda.is_available() else "cpu"
    print(f"Device: {device}")
    print(f"Format: Question-Answer with Conservative parameters")
    
    # Load tokenizer
    print("\nLoading local tokenizer...")
    tokenizer = AutoTokenizer.from_pretrained(MODEL_PATH, local_files_only=True)
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token
    print("Local tokenizer loaded")
    
    # Patch model loading
    original_name_func = patch_model_loading()
    original_config_func = patch_model_config_loading()
    
    all_results = []
    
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
        
        # Process all prompts
        for i, prompt_data in enumerate(test_prompts):
            result = analyze_single_prompt(prompt_data, replacement_model, tokenizer, i, len(test_prompts))
            all_results.append(result)
            
            # Save intermediate results every 20 prompts
            if (i + 1) % 20 == 0:
                intermediate_file = os.path.join(LOG_DIR, f"intermediate_{i+1}samples_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json")
                with open(intermediate_file, 'w') as f:
                    json.dump(all_results, f, indent=2)
                print(f"Intermediate results saved: {i+1}/{len(test_prompts)} samples")
            
            # Clean GPU memory
            if device.startswith("cuda"):
                torch.cuda.empty_cache()
        
        # Comprehensive analysis
        pattern_analysis = analyze_comprehensive_patterns(all_results)
        
        # Save final results
        output_file = os.path.join(LOG_DIR, f"comprehensive_analysis_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json")
        final_data = save_comprehensive_results(all_results, pattern_analysis, output_file)
        
        # Print final summary
        print(f"\n{'='*80}")
        print("FINAL SUMMARY")
        print('='*80)
        
        category_analysis = pattern_analysis[0]
        for category, analysis in category_analysis.items():
            print(f"\n{category.upper()} ({analysis['sample_count']} samples):")
            print(f"  Confidence: {analysis['min_confidence']:.3f} - {analysis['max_confidence']:.3f} (avg: {analysis['avg_confidence']:.3f})")
            print(f"  Best: {analysis['high_confidence_examples'][0][0]} → {analysis['high_confidence_examples'][0][1]} ({analysis['high_confidence_examples'][0][2]:.3f})")
            print(f"  Worst: {analysis['low_confidence_examples'][0][0]} → {analysis['low_confidence_examples'][0][1]} ({analysis['low_confidence_examples'][0][2]:.3f})")
        
        return final_data
        
    finally:
        import transformer_lens.loading_from_pretrained as loading
        loading.get_official_model_name = original_name_func
        loading.get_pretrained_model_config = original_config_func

if __name__ == "__main__":
    os.environ['TOKENIZERS_PARALLELISM'] = 'false'
    main()
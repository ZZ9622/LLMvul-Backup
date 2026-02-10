"""
Extract random data samples from source file and save to new file.
This script loads non-vulnerable code samples and extracts a random subset.
"""

import pandas as pd 
import random
import json
from pathlib import Path

# Configuration
CLEANED_NONVUL_PATH = '/home/chun7871/lu2025-17-14/chun7871/data/primenonvul_cleaned.jsonl'
PREDICTED_NONVUL_INDICES_PATH = '/home/chun7871/lu2025-17-14/chun7871/log/20251025_123844/predicted_nonvul_sample_indices.json'
EXTRACTED_NONVUL_PATH = '/home/chun7871/lu2025-17-14/chun7871/data/primenonvul236.jsonl'
NUMBER_OF_NONVUL_SAMPLES = 236

# Vulnerable data configuration
CLEANED_VUL_PATH = '/home/chun7871/lu2025-17-14/chun7871/data/primevul_cleaned.jsonl'
PREDICTED_VUL_INDICES_PATH = '/home/chun7871/lu2025-17-14/chun7871/log/20251025_192645/non_unknown_sample_indices.json'
EXTRACTED_VUL_PATH = '/home/chun7871/lu2025-17-14/chun7871/data/primevul236.jsonl'
NUMBER_OF_VUL_SAMPLES = 236

def read_json_lines(file_path):
    """
    Manually parse JSON Lines file line by line with error handling.
    
    Args:
        file_path: Path to the JSONL file
        
    Returns:
        List of dictionaries containing the parsed data
    """
    data = []
    with open(file_path, 'r', encoding='utf-8') as file:
        for line_number, line in enumerate(file, start=1):
            try:
                data.append(json.loads(line))
            except json.JSONDecodeError as e:
                print(f"Error parsing line {line_number}: {e}")
    return data

def load_indices(indices_path):
    """
    Load sample indices from JSON file.
    
    Args:
        indices_path: Path to the indices JSON file
        
    Returns:
        List of indices
    """
    with open(indices_path, "r", encoding="utf-8") as f:
        indices_data = json.load(f)
        
        # Check if the data itself is a list
        if isinstance(indices_data, list):
            print("JSON file contains a direct list of indices")
            return indices_data
        
        # Try common key names
        possible_keys = [
            "indices",
            "predicted_nonvul_sample_indices",
            "sample_indices",
            "nonvul_indices"
        ]
        
        for key in possible_keys:
            if key in indices_data:
                indices = indices_data[key]
                print(f"Found {len(indices)} indices under key: '{key}'")
                
                # Print metadata if available
                if "total_samples" in indices_data:
                    print(f"  Total samples in source: {indices_data['total_samples']}")
                if "predicted_nonvul_count" in indices_data:
                    print(f"  Predicted non-vulnerable count: {indices_data['predicted_nonvul_count']}")
                if "predicted_nonvul_ratio" in indices_data:
                    print(f"  Predicted non-vulnerable ratio: {indices_data['predicted_nonvul_ratio']:.2f}%")
                
                return indices
        
        # If still not found, print the structure and raise error
        print(f"Available keys in JSON: {list(indices_data.keys())}")
        raise KeyError(f"Could not find indices. Available keys: {list(indices_data.keys())}")

def extract_random_samples(data_path, indices_path, output_path, num_samples):
    """
    Extract random samples from dataset based on provided indices.
    The indices refer to the 'idx' field in the data, not DataFrame row positions.
    
    Args:
        data_path: Path to the source JSONL file
        indices_path: Path to the indices JSON file
        output_path: Path to save extracted samples
        num_samples: Number of samples to extract
    """
    print(f"Loading data from {data_path}...")
    
    # Load the cleaned non-vulnerable data using manual parsing
    cleaned_nonvul_data = pd.DataFrame(read_json_lines(data_path))
    print(f"Loaded {len(cleaned_nonvul_data)} records from source file")
    
    # Check if 'idx' column exists
    if 'idx' not in cleaned_nonvul_data.columns:
        print(f"\n❌ Error: 'idx' column not found in data!")
        print(f"Available columns: {list(cleaned_nonvul_data.columns)}")
        return
    
    # Get the range of idx values in the data
    idx_min = cleaned_nonvul_data['idx'].min()
    idx_max = cleaned_nonvul_data['idx'].max()
    print(f"'idx' field range in data: {idx_min} to {idx_max}")
    
    # Load the predicted non-vulnerable sample indices
    print(f"\nLoading indices from {indices_path}...")
    predicted_indices = load_indices(indices_path)
    print(f"Found {len(predicted_indices)} indices in index file")
    
    # Check range of indices in the file
    file_idx_min = min(predicted_indices)
    file_idx_max = max(predicted_indices)
    print(f"Index range in file: {file_idx_min} to {file_idx_max}")
    
    # Create a set of available idx values for faster lookup
    available_idx_set = set(cleaned_nonvul_data['idx'].values)
    
    # Filter to only include indices that exist in the data
    valid_indices = [idx for idx in predicted_indices if idx in available_idx_set]
    invalid_count = len(predicted_indices) - len(valid_indices)
    
    if invalid_count > 0:
        print(f"\n⚠ Warning: {invalid_count} indices not found in the data file")
        print(f"Valid indices remaining: {len(valid_indices)}")
    
    if len(valid_indices) == 0:
        print("\n❌ Error: No matching indices found!")
        print("\nPossible reasons:")
        print("1. The indices file was generated from a different dataset")
        print("2. The data file has been filtered")
        print("3. The 'idx' values don't match between files")
        return
    
    # Validate number of samples
    if num_samples > len(valid_indices):
        print(f"\n⚠ Warning: Requested {num_samples} samples but only {len(valid_indices)} valid indices available")
        num_samples = len(valid_indices)
        print(f"Adjusting to extract all {num_samples} valid samples")
    
    # Randomly sample from valid indices
    print(f"\nRandomly sampling {num_samples} indices from {len(valid_indices)} valid indices...")
    random_sample_indices = random.sample(valid_indices, num_samples)
    
    # Extract corresponding samples by matching 'idx' field
    print(f"Extracting samples based on 'idx' field...")
    extracted_data = cleaned_nonvul_data[cleaned_nonvul_data['idx'].isin(random_sample_indices)]
    
    # Verify we got the right number of samples
    if len(extracted_data) != num_samples:
        print(f"⚠ Warning: Expected {num_samples} samples but got {len(extracted_data)}")
    
    # Save extracted samples
    print(f"Saving to {output_path}...")
    extracted_data.to_json(output_path, lines=True, orient='records')
    
    print(f"\n✓ Successfully extracted {len(extracted_data)} samples")
    print(f"  - Source: {data_path}")
    print(f"  - Output: {output_path}")
    print(f"  - Sample of extracted 'idx' values: {sorted(random_sample_indices[:10])}..." if len(random_sample_indices) > 10 else f"  - Extracted 'idx' values: {sorted(random_sample_indices)}")

def main():
    """Main execution function."""
    # Set random seed for reproducibility (optional)
    # random.seed(42)
    
    print("="*80)
    print("EXTRACTING NON-VULNERABLE SAMPLES")
    print("="*80)
    extract_random_samples(
        data_path=CLEANED_NONVUL_PATH,
        indices_path=PREDICTED_NONVUL_INDICES_PATH,
        output_path=EXTRACTED_NONVUL_PATH,
        num_samples=NUMBER_OF_NONVUL_SAMPLES
    )
    
    print("\n" + "="*80)
    print("EXTRACTING VULNERABLE SAMPLES")
    print("="*80)
    extract_random_samples(
        data_path=CLEANED_VUL_PATH,
        indices_path=PREDICTED_VUL_INDICES_PATH,
        output_path=EXTRACTED_VUL_PATH,
        num_samples=NUMBER_OF_VUL_SAMPLES
    )
    
    print("\n" + "="*80)
    print("EXTRACTION COMPLETE")
    print("="*80)
    print(f"Non-vulnerable samples: {EXTRACTED_NONVUL_PATH}")
    print(f"Vulnerable samples: {EXTRACTED_VUL_PATH}")

if __name__ == "__main__":
    main()

import torch
import os

model_path = r"c:\Users\ASUS\.gemini\antigravity\scratch\oral-ulcer-tracker\models\HF_UNet.pth"
device = 'cpu'

try:
    checkpoint = torch.load(model_path, map_location=device)
    state_dict = checkpoint
    if isinstance(checkpoint, dict):
        if 'model_state_dict' in checkpoint:
            state_dict = checkpoint['model_state_dict']
        elif 'state_dict' in checkpoint:
            state_dict = checkpoint['state_dict']
            
    # Inspect keys
    print("Listing keys 50 to 150:")
    keys = list(state_dict.keys())
    for key in keys[50:150]:
        print(f"{key}: {state_dict[key].shape}")
    
except Exception as e:
    print(f"Error: {e}")

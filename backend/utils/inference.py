"""
Model inference utilities
"""
import torch
import numpy as np
import cv2
from scipy import ndimage


def run_inference(model, image_tensor, device='cpu'):
    """
    Run inference on preprocessed image
    
    Args:
        model: HF-UNet model
        image_tensor: Preprocessed image tensor
        device: Device to run on ('cpu' or 'cuda')
    
    Returns:
        Segmentation mask (numpy array)
    """
    model.eval()
    with torch.no_grad():
        image_tensor = image_tensor.to(device)
        output = model(image_tensor)
        mask = output.squeeze().cpu().numpy()
    
    return mask


def postprocess_mask(mask, threshold=0.35, min_area=40):
    """
    Post-process segmentation mask for better sensitivity to ulcers.

    Lower threshold (0.35) helps capture fainter or smaller ulcer regions;
    min_area (40 px) removes speckle while keeping small lesions.
    """
    binary_mask = (mask > threshold).astype(np.uint8)

    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
    binary_mask = cv2.morphologyEx(binary_mask, cv2.MORPH_CLOSE, kernel)

    labeled, num_features = ndimage.label(binary_mask)
    if num_features > 0:
        sizes = ndimage.sum(binary_mask, labeled, range(num_features + 1))
        mask_sizes = sizes < min_area
        remove_pixel = mask_sizes[labeled]
        binary_mask[remove_pixel] = 0

    binary_mask = cv2.morphologyEx(binary_mask, cv2.MORPH_OPEN, kernel)
    return binary_mask


def calculate_ulcer_metrics(mask):
    """
    Calculate metrics from segmentation mask
    
    Args:
        mask: Binary segmentation mask
    
    Returns:
        Dictionary with metrics
    """
    # Total pixels in ulcer region
    ulcer_area_pixels = np.sum(mask > 0)
    
    # Total image pixels
    total_pixels = mask.shape[0] * mask.shape[1]
    
    # Ulcer percentage
    ulcer_percentage = (ulcer_area_pixels / total_pixels) * 100
    
    # Find centroid
    if ulcer_area_pixels > 0:
        moments = cv2.moments(mask.astype(np.uint8))
        if moments['m00'] != 0:
            cx = moments['m10'] / moments['m00']
            cy = moments['m01'] / moments['m00']
        else:
            cx, cy = 0, 0
    else:
        cx, cy = 0, 0
    
    # Find contours for perimeter
    contours, _ = cv2.findContours(mask.astype(np.uint8), 
                                   cv2.RETR_EXTERNAL, 
                                   cv2.CHAIN_APPROX_SIMPLE)
    perimeter = sum([cv2.arcLength(cnt, True) for cnt in contours])
    
    # Calculate circularity (4π*area/perimeter²)
    if perimeter > 0:
        circularity = (4 * np.pi * ulcer_area_pixels) / (perimeter ** 2)
    else:
        circularity = 0
    
    return {
        'ulcer_area_pixels': int(ulcer_area_pixels),
        'total_pixels': int(total_pixels),
        'ulcer_percentage': float(ulcer_percentage),
        'centroid_x': float(cx),
        'centroid_y': float(cy),
        'perimeter': float(perimeter),
        'circularity': float(circularity)
    }


def detect_ulcer(model, image_tensor, device='cpu'):
    """
    Complete ulcer detection pipeline
    
    Args:
        model: HF-UNet model
        image_tensor: Preprocessed image tensor
        device: Device to run on
    
    Returns:
        Dictionary with mask and metrics
    """
    # Run inference
    mask = run_inference(model, image_tensor, device)
    
    # Post-process
    binary_mask = postprocess_mask(mask)
    
    # Calculate metrics
    metrics = calculate_ulcer_metrics(binary_mask)
    
    return {
        'mask': binary_mask,
        'raw_mask': mask,
        'metrics': metrics
    }


def batch_inference(model, image_tensors, device='cpu'):
    """
    Run inference on batch of images
    
    Args:
        model: HF-UNet model
        image_tensors: List of image tensors or batched tensor
        device: Device to run on
    
    Returns:
        List of results
    """
    model.eval()
    results = []
    
    with torch.no_grad():
        if isinstance(image_tensors, list):
            for img_tensor in image_tensors:
                result = detect_ulcer(model, img_tensor, device)
                results.append(result)
        else:
            # Batched tensor
            image_tensors = image_tensors.to(device)
            outputs = model(image_tensors)
            
            for i in range(outputs.shape[0]):
                mask = outputs[i].squeeze().cpu().numpy()
                binary_mask = postprocess_mask(mask)
                metrics = calculate_ulcer_metrics(binary_mask)
                
                results.append({
                    'mask': binary_mask,
                    'raw_mask': mask,
                    'metrics': metrics
                })
    
    return results

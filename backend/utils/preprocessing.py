"""
Image preprocessing utilities for oral ulcer detection
"""
import cv2
import numpy as np
from PIL import Image
import torch


def preprocess_image(image_path, target_size=256):
    """
    Preprocess image for HF-UNet model
    
    Args:
        image_path: Path to input image
        target_size: Target size for model (default 256x256)
    
    Returns:
        Preprocessed image as tensor, original image, original size
    """
    # Read image
    img = cv2.imread(image_path)
    if img is None:
        raise ValueError(f"Could not read image: {image_path}")
    
    original_size = img.shape[:2]
    img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
    
    # Resize to target size
    img_resized = cv2.resize(img_rgb, (target_size, target_size), 
                            interpolation=cv2.INTER_AREA)
    
    # Apply preprocessing
    img_processed = apply_preprocessing(img_resized)
    
    # Convert to tensor
    img_tensor = image_to_tensor(img_processed)
    
    return img_tensor, img_rgb, original_size


def apply_preprocessing(image):
    """
    Apply preprocessing steps: noise reduction and contrast enhancement
    
    Args:
        image: Input image (RGB numpy array)
    
    Returns:
        Preprocessed image
    """
    # Noise reduction using bilateral filter
    img_denoised = cv2.bilateralFilter(image, 9, 75, 75)
    
    # Convert to LAB color space for better contrast enhancement
    lab = cv2.cvtColor(img_denoised, cv2.COLOR_RGB2LAB)
    l, a, b = cv2.split(lab)
    
    # Apply CLAHE (Contrast Limited Adaptive Histogram Equalization)
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    l_enhanced = clahe.apply(l)
    
    # Merge channels and convert back to RGB
    lab_enhanced = cv2.merge([l_enhanced, a, b])
    img_enhanced = cv2.cvtColor(lab_enhanced, cv2.COLOR_LAB2RGB)
    
    return img_enhanced


def image_to_tensor(image):
    """
    Convert image to PyTorch tensor
    
    Args:
        image: Input image (RGB numpy array)
    
    Returns:
        Image tensor normalized for model input
    """
    # Normalize to [0, 1]
    img_float = image.astype(np.float32) / 255.0
    
    # Convert to tensor (C, H, W)
    img_tensor = torch.from_numpy(img_float).permute(2, 0, 1)
    
    # Add batch dimension
    img_tensor = img_tensor.unsqueeze(0)
    
    return img_tensor


def tensor_to_image(tensor):
    """
    Convert tensor back to image
    
    Args:
        tensor: PyTorch tensor
    
    Returns:
        Image as numpy array
    """
    # Remove batch dimension if present
    if tensor.dim() == 4:
        tensor = tensor.squeeze(0)
    
    # Convert to numpy and transpose
    img = tensor.cpu().detach().numpy()
    
    if img.shape[0] in [1, 3]:  # (C, H, W)
        img = np.transpose(img, (1, 2, 0))
    
    # Scale to [0, 255]
    if img.max() <= 1.0:
        img = (img * 255).astype(np.uint8)
    
    return img


def create_overlay(original_image, mask, alpha=0.5, color=(255, 0, 0)):
    """
    Create overlay of segmentation mask on original image
    
    Args:
        original_image: Original image (RGB)
        mask: Binary segmentation mask
        alpha: Transparency factor
        color: Color for mask overlay (default red)
    
    Returns:
        Image with mask overlay
    """
    # Ensure images are the same size
    if original_image.shape[:2] != mask.shape[:2]:
        mask = cv2.resize(mask, (original_image.shape[1], original_image.shape[0]))
    
    # Create colored mask
    overlay = original_image.copy()
    mask_binary = (mask > 0.5).astype(np.uint8)
    
    # Apply color to mask regions
    overlay[mask_binary == 1] = overlay[mask_binary == 1] * (1 - alpha) + \
                                 np.array(color) * alpha
    
    return overlay.astype(np.uint8)


def create_annotated_image(original_image, mask, healing_status=None, ulcer_area=None):
    """
    Create annotated image with circles/contours around ulcers and healing indicators
    
    Args:
        original_image: Original image (RGB)
        mask: Binary segmentation mask
        healing_status: Dictionary with 'is_healing', 'percentage', 'change' (optional)
        ulcer_area: Ulcer area in pixels (optional)
    
    Returns:
        Annotated image with contours, circles, and text
    """
    # Ensure images are the same size
    if original_image.shape[:2] != mask.shape[:2]:
        mask = cv2.resize(mask, (original_image.shape[1], original_image.shape[0]))
    
    # Create base overlay
    annotated = original_image.copy()
    mask_binary = (mask > 0.5).astype(np.uint8)
    
    # Apply semi-transparent overlay
    overlay = annotated.copy()
    overlay[mask_binary == 1] = overlay[mask_binary == 1] * 0.6 + np.array([255, 0, 0]) * 0.4
    annotated = overlay.astype(np.uint8)
    
    # Find contours
    contours, _ = cv2.findContours(mask_binary, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    
    if contours:
        # Get the largest contour (main ulcer region)
        largest_contour = max(contours, key=cv2.contourArea)
        
        # Determine color based on healing status
        if healing_status and 'is_healing' in healing_status:
            contour_color = (0, 255, 0) if healing_status['is_healing'] else (255, 0, 0)  # Green for healing, red for growing
            circle_color = contour_color
        else:
            contour_color = (255, 255, 0)  # Yellow for first/no comparison
            circle_color = contour_color
        
        # Draw contours with thicker line
        cv2.drawContours(annotated, [largest_contour], -1, contour_color, 3)
        
        # Calculate and draw minimum enclosing circle
        (x, y), radius = cv2.minEnclosingCircle(largest_contour)
        center = (int(x), int(y))
        radius = int(radius)
        cv2.circle(annotated, center, radius, circle_color, 2)
        
        # Draw bounding rectangle
        x, y, w, h = cv2.boundingRect(largest_contour)
        cv2.rectangle(annotated, (x, y), (x + w, y + h), circle_color, 2)
        
        # Add text annotations
        text_y = y - 10 if y > 50 else y + h + 30
        
        # Area text
        if ulcer_area:
            area_text = f"Area: {ulcer_area} px"
            cv2.putText(annotated, area_text, (x, text_y), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
            cv2.putText(annotated, area_text, (x, text_y), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, circle_color, 1)
            text_y += 25
        
        # Healing status text
        if healing_status and 'percentage' in healing_status:
            healing_text = f"Healing: {healing_status['percentage']:.1f}%"
            cv2.putText(annotated, healing_text, (x, text_y), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
            cv2.putText(annotated, healing_text, (x, text_y), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, circle_color, 1)
            text_y += 25
        
        # Change from previous
        if healing_status and 'change' in healing_status and healing_status['change'] is not None:
            change = healing_status['change']
            if change > 0:
                change_text = f"+{change:.1f}% from prev"
            else:
                change_text = f"{change:.1f}% from prev"
            cv2.putText(annotated, change_text, (x, text_y), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
            cv2.putText(annotated, change_text, (x, text_y), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, circle_color, 1)
    
    return annotated


def augment_image(image):
    """
    Apply data augmentation (for training purposes)
    
    Args:
        image: Input image
    
    Returns:
        Augmented image
    """
    # Random horizontal flip
    if np.random.rand() > 0.5:
        image = cv2.flip(image, 1)
    
    # Random rotation
    angle = np.random.uniform(-15, 15)
    h, w = image.shape[:2]
    M = cv2.getRotationMatrix2D((w/2, h/2), angle, 1.0)
    image = cv2.warpAffine(image, M, (w, h))
    
    # Random brightness adjustment
    brightness = np.random.uniform(0.8, 1.2)
    image = np.clip(image * brightness, 0, 255).astype(np.uint8)
    
    return image


def save_image(image, output_path):
    """
    Save image to file
    
    Args:
        image: Image to save (numpy array)
        output_path: Output file path
    """
    if image.dtype != np.uint8:
        image = (image * 255).astype(np.uint8) if image.max() <= 1.0 else image.astype(np.uint8)
    
    # Convert RGB to BGR for OpenCV
    if len(image.shape) == 3 and image.shape[2] == 3:
        image = cv2.cvtColor(image, cv2.COLOR_RGB2BGR)
    
    cv2.imwrite(output_path, image)

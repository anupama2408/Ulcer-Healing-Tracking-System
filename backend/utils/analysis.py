"""
Healing progress analysis utilities
"""
from datetime import datetime, timedelta
import numpy as np
from scipy import stats


def calculate_healing_percentage(initial_area, current_area):
    """
    Calculate healing percentage based on ulcer area
    
    Args:
        initial_area: Ulcer area in first image (pixels)
        current_area: Current ulcer area (pixels)
    
    Returns:
        Healing percentage (0-100)
    """
    if initial_area == 0:
        return 0.0
    
    healing = ((initial_area - current_area) / initial_area) * 100
    healing = max(0, min(100, healing))  # Clamp to [0, 100]
    
    return healing


def analyze_healing_progress(images_data):
    """
    Analyze healing progress from multiple images
    
    Args:
        images_data: List of image dictionaries with area and date
        
    Returns:
        Dictionary with analysis results
    """
    if not images_data:
        return None
    
    # Sort by upload date
    sorted_images = sorted(images_data, key=lambda x: x['upload_date'])
    
    if len(sorted_images) == 0:
        return None
    
    initial_area = sorted_images[0]['ulcer_area_pixels']

    # Build healing data with datetime for trend; use ISO string in output for JSON
    healing_data = []
    for img in sorted_images:
        healing_pct = calculate_healing_percentage(initial_area, img['ulcer_area_pixels'])
        ud = img['upload_date']
        healing_data.append({
            'date': ud.isoformat() if hasattr(ud, 'isoformat') else str(ud),
            'area': img['ulcer_area_pixels'],
            'healing_percentage': healing_pct,
            'image_id': img['id']
        })

    first_dt = sorted_images[0]['upload_date']
    last_dt = sorted_images[-1]['upload_date']
    try:
        delta = last_dt - first_dt
        days_span = max(0, delta.days)
    except (TypeError, AttributeError):
        days_span = 0

    current_healing = healing_data[-1]['healing_percentage']
    current_area = healing_data[-1]['area']

    # Trend needs datetime for day offset calculation
    trend_data = [{'date': img['upload_date'], 'healing_percentage': healing_data[i]['healing_percentage']}
                 for i, img in enumerate(sorted_images)]
    trend = calculate_trend(trend_data)

    if len(healing_data) > 1 and days_span > 0:
        avg_healing_rate = current_healing / days_span
    else:
        avg_healing_rate = 0.0

    return {
        'initial_area': initial_area,
        'current_area': current_area,
        'current_healing_percentage': current_healing,
        'average_healing_rate': avg_healing_rate,
        'trend': trend,
        'healing_timeline': healing_data,
        'total_days': days_span
    }


def calculate_trend(healing_data):
    """
    Calculate healing trend using linear regression.

    Uses fractional days (including time) so same-day uploads still get distinct
    x values and regression does not fail with "all x values identical".
    """
    if len(healing_data) < 2:
        return 'insufficient_data'

    first_date = healing_data[0]['date']
    # Use fractional days (seconds / 86400) so same-day uploads have distinct x
    try:
        days = [(item['date'] - first_date).total_seconds() / 86400.0 for item in healing_data]
    except (TypeError, AttributeError):
        days = [float(i) for i in range(len(healing_data))]
    healing_pcts = [item['healing_percentage'] for item in healing_data]

    # If all x values are still identical (e.g. no total_seconds), avoid linregress
    if len(set(days)) <= 1 or (max(days) - min(days)) < 1e-9:
        # Fallback: compare first vs last healing
        first_pct = healing_pcts[0]
        last_pct = healing_pcts[-1]
        diff = last_pct - first_pct
        if diff > 5:
            return 'improving'
        if diff < -5:
            return 'worsening'
        return 'stable'

    # Linear regression
    try:
        slope, intercept, r_value, p_value, std_err = stats.linregress(days, healing_pcts)
    except Exception:
        return 'stable'

    # Interpret slope (% per day)
    if slope > 2:
        return 'improving'
    elif slope > 0:
        return 'slowly_improving'
    elif slope > -1:
        return 'stable'
    else:
        return 'worsening'


def check_alerts(healing_progress, threshold_days=7, threshold_percentage=10):
    """
    Check if alerts should be generated
    
    Args:
        healing_progress: Healing progress dictionary
        threshold_days: Days before alert if no improvement
        threshold_percentage: Minimum healing percentage expected
    
    Returns:
        List of alerts
    """
    alerts = []
    
    if not healing_progress:
        return alerts
    
    total_days = healing_progress['total_days']
    current_healing = healing_progress['current_healing_percentage']
    trend = healing_progress['trend']
    
    # Alert: Slow healing
    if total_days >= threshold_days and current_healing < threshold_percentage:
        alerts.append({
            'type': 'slow_healing',
            'message': f'Ulcer has shown only {current_healing:.1f}% healing after {total_days} days. '
                      f'Consider consulting a doctor for evaluation.'
        })
    
    # Alert: No improvement
    if total_days >= 3 and current_healing < 5:
        alerts.append({
            'type': 'no_improvement',
            'message': f'Ulcer shows minimal improvement ({current_healing:.1f}%) after {total_days} days. '
                      f'Medical consultation recommended.'
        })
    
    # Alert: Worsening
    if trend == 'worsening':
        alerts.append({
            'type': 'growth',
            'message': 'Ulcer appears to be growing or not healing properly. '
                      'Immediate medical consultation recommended.'
        })
    
    # Alert: Extended duration
    if total_days >= 14 and current_healing < 80:
        alerts.append({
            'type': 'extended_duration',
            'message': f'Ulcer has persisted for {total_days} days with {current_healing:.1f}% healing. '
                      f'Please consult a healthcare provider to rule out serious conditions.'
        })
    
    return alerts


def generate_report_data(session, images):
    """
    Generate comprehensive report data
    
    Args:
        session: Upload session object
        images: List of image objects
    
    Returns:
        Dictionary with report data
    """
    # Convert images to data format
    images_data = []
    for img in images:
        images_data.append({
            'id': img.id,
            'upload_date': img.upload_date,
            'ulcer_area_pixels': img.ulcer_area_pixels,
            'ulcer_percentage': img.ulcer_percentage,
            'centroid_x': img.ulcer_centroid_x,
            'centroid_y': img.ulcer_centroid_y
        })
    
    # Analyze healing
    healing_progress = analyze_healing_progress(images_data)
    
    if healing_progress is None:
        return None
    
    # Check alerts
    alerts = check_alerts(healing_progress)
    
    # Generate summary
    summary = generate_summary(healing_progress, len(images))
    
    return {
        'session_name': session.session_name,
        'created_at': session.created_at.isoformat(),
        'total_images': len(images),
        'healing_progress': healing_progress,
        'alerts': alerts,
        'summary': summary
    }


def generate_summary(healing_progress, num_images):
    """
    Generate text summary of healing progress
    
    Args:
        healing_progress: Healing progress data
        num_images: Number of images tracked
    
    Returns:
        Summary text
    """
    current_healing = healing_progress['current_healing_percentage']
    total_days = healing_progress['total_days']
    trend = healing_progress['trend']
    avg_rate = healing_progress['average_healing_rate']
    
    summary = f"Tracking Summary:\\n"
    summary += f"- Total tracking period: {total_days} days\\n"
    summary += f"- Number of images: {num_images}\\n"
    summary += f"- Current healing: {current_healing:.1f}%\\n"
    summary += f"- Average healing rate: {avg_rate:.2f}% per day\\n"
    summary += f"- Trend: {trend.replace('_', ' ').title()}\\n\\n"
    
    if current_healing >= 80:
        summary += "Excellent progress! The ulcer is healing well."
    elif current_healing >= 50:
        summary += "Good progress. Continue monitoring."
    elif current_healing >= 20:
        summary += "Moderate progress. Keep tracking and maintain oral hygiene."
    else:
        summary += "Limited progress observed. Consider consulting a healthcare provider."
    
    return summary


def predict_healing_time(healing_progress):
    """
    Predict estimated time to full healing
    
    Args:
        healing_progress: Healing progress data
    
    Returns:
        Estimated days to 100% healing (or None if not predictable)
    """
    if not healing_progress or healing_progress['average_healing_rate'] <= 0:
        return None
    
    current_healing = healing_progress['current_healing_percentage']
    avg_rate = healing_progress['average_healing_rate']
    
    remaining_healing = 100 - current_healing
    estimated_days = remaining_healing / avg_rate
    
    return int(estimated_days)

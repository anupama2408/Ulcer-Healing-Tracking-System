"""
Image upload and detection routes
"""
from flask import Blueprint, request, jsonify, send_file
from werkzeug.utils import secure_filename
import os
from datetime import datetime

from models.database import db, Image, UploadSession
from routes.auth import token_required
from config import Config

upload_bp = Blueprint('upload', __name__, url_prefix='/api')

# Global model (will be initialized in app.py)
model = None
device = None


def init_model(loaded_model, loaded_device):
    """Initialize the global model"""
    global model, device
    model = loaded_model
    device = loaded_device


@upload_bp.route('/upload', methods=['POST'])
@token_required
def upload_image(current_user):
    """Upload and process an ulcer image"""
    try:
        # Check if file is present
        if 'image' not in request.files:
            return jsonify({'error': 'No image file provided'}), 400
        
        file = request.files['image']
        
        if file.filename == '':
            return jsonify({'error': 'No file selected'}), 400
        
        if not Config.allowed_file(file.filename):
            return jsonify({'error': 'Invalid file type. Allowed: ' + ', '.join(Config.ALLOWED_EXTENSIONS)}), 400
        
        # Get session ID
        session_id = request.form.get('session_id')
        session_name = request.form.get('session_name')
        
        # Create or get session
        if session_id:
            session = UploadSession.query.filter_by(id=session_id, user_id=current_user.id).first()
            if not session:
                return jsonify({'error': 'Session not found'}), 404
        elif session_name:
            session = UploadSession(user_id=current_user.id, session_name=session_name)
            db.session.add(session)
            db.session.commit()
        else:
            return jsonify({'error': 'Session ID or name required'}), 400
        
        # Save file
        filename = secure_filename(f"{current_user.id}_{session.id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{file.filename}")
        filepath = os.path.join(Config.UPLOAD_FOLDER, filename)
        file.save(filepath)
        
        # Process image
        from utils.preprocessing import preprocess_image, create_annotated_image, save_image
        from utils.inference import detect_ulcer
        from utils.analysis import calculate_healing_percentage
        
        # Preprocess
        img_tensor, original_img, original_size = preprocess_image(filepath)
        
        # Run detection
        if model is None:
            return jsonify({'error': 'Model not initialized'}), 500
        
        result = detect_ulcer(model, img_tensor, device)
        
        # Get previous images to calculate healing status
        session_images = Image.query.filter_by(session_id=session.id).order_by(Image.upload_date).all()
        
        healing_status = None
        if session_images:
            # Calculate healing compared to first image
            first_area = session_images[0].ulcer_area_pixels
            current_area = result['metrics']['ulcer_area_pixels']
            healing_percentage = calculate_healing_percentage(first_area, current_area)
            
            # Calculate change from previous image
            previous_area = session_images[-1].ulcer_area_pixels
            previous_healing = calculate_healing_percentage(first_area, previous_area)
            healing_change = healing_percentage - previous_healing
            
            healing_status = {
                'percentage': healing_percentage,
                'is_healing': current_area < previous_area,  # True if area decreased
                'change': healing_change
            }
        
        # Create annotated segmentation with circles, contours and healing indicators
        segmentation_filename = filename.replace('.', '_seg.')
        segmentation_path = os.path.join(Config.UPLOAD_FOLDER, segmentation_filename)
        
        import cv2
        annotated = create_annotated_image(
            original_img, 
            result['mask'], 
            healing_status=healing_status,
            ulcer_area=result['metrics']['ulcer_area_pixels']
        )
        save_image(annotated, segmentation_path)
        
        # Save to database
        image_record = Image(
            session_id=session.id,
            image_path=filepath,
            segmentation_path=segmentation_path,
            ulcer_area_pixels=result['metrics']['ulcer_area_pixels'],
            ulcer_percentage=result['metrics']['ulcer_percentage'],
            ulcer_centroid_x=result['metrics']['centroid_x'],
            ulcer_centroid_y=result['metrics']['centroid_y']
        )
        
        # Calculate healing score if not first image
        if session_images:
            first_area = session_images[0].ulcer_area_pixels
            image_record.healing_score = calculate_healing_percentage(first_area, result['metrics']['ulcer_area_pixels'])
        else:
            image_record.healing_score = 0.0
        
        db.session.add(image_record)
        db.session.commit()
        
        # Determine healing status and generate precautions
        status = "baseline"
        status_message = "This is your baseline image for tracking."
        change_from_previous = None
        precautions = [
            "Take photos at the same time each day for accurate tracking",
            "Maintain good oral hygiene - brush gently twice daily",
            "Avoid spicy, acidic, or rough foods that may irritate the ulcer",
            "Stay hydrated and get adequate rest"
        ]
        
        if session_images:
            previous_area = session_images[-1].ulcer_area_pixels
            current_area = result['metrics']['ulcer_area_pixels']
            area_diff = previous_area - current_area
            percent_change = (area_diff / previous_area) * 100 if previous_area > 0 else 0
            
            if abs(percent_change) < 5:  # Less than 5% change = stable
                status = "stable"
                status_message = "No significant change detected. Continue monitoring closely."
                change_from_previous = f"{percent_change:+.1f}%"
                precautions = [
                    "Monitor for any changes over the next 24-48 hours",
                    "If no improvement in 3 days, consult a healthcare provider",
                    "Continue current treatment regimen",
                    "Avoid irritating foods (spicy, acidic, hot)",
                    "Use saltwater rinses 2-3 times daily"
                ]
            elif percent_change > 5:  # Area decreased = healing
                status = "healing"
                status_message = "Great news! Your ulcer is healing nicely."
                change_from_previous = f"{percent_change:+.1f}%"
                precautions = [
                    "Continue your current treatment - it's working!",
                    "Maintain excellent oral hygiene",
                    "Keep avoiding irritating foods",
                    "Stay consistent with saltwater rinses",
                    "Expected to fully heal in a few more days"
                ]
            else:  # Area increased = growing
                status = "growing"
                status_message = "⚠️ Warning: Your ulcer has grown. Medical attention recommended."
                change_from_previous = f"{percent_change:+.1f}%"
                precautions = [
                    "⚠️ CONSULT A DOCTOR OR DENTIST IMMEDIATELY",
                    "Growing ulcers may indicate infection or other issues",
                    "Avoid touching the ulcer with fingers or tongue",
                    "Do not use over-the-counter treatments without medical advice",
                    "Keep the area clean with gentle saltwater rinses",
                    "Monitor for fever, swelling, or severe pain"
                ]
        
        return jsonify({
            'message': 'Image uploaded and processed successfully',
            'image': image_record.to_dict(),
            'metrics': result['metrics'],
            'session_id': session.id,
            'status': status,
            'status_message': status_message,
            'change_from_previous': change_from_previous,
            'precautions': precautions
        }), 201
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


@upload_bp.route('/sessions', methods=['GET', 'POST'])
@token_required
def manage_sessions(current_user):
    """Get all sessions or create new session"""
    if request.method == 'GET':
        try:
            sessions = UploadSession.query.filter_by(user_id=current_user.id).order_by(UploadSession.created_at.desc()).all()
            return jsonify({
                'sessions': [s.to_dict() for s in sessions]
            }), 200
        except Exception as e:
            return jsonify({'error': str(e)}), 500
    
    elif request.method == 'POST':
        try:
            data = request.get_json()
            
            if not data or not data.get('session_name'):
                return jsonify({'error': 'Session name required'}), 400
            
            session = UploadSession(
                user_id=current_user.id,
                session_name=data['session_name']
            )
            
            db.session.add(session)
            db.session.commit()
            
            return jsonify({
                'message': 'Session created successfully',
                'session': session.to_dict()
            }), 201
            
        except Exception as e:
            db.session.rollback()
            return jsonify({'error': str(e)}), 500


@upload_bp.route('/sessions/<int:session_id>', methods=['DELETE'])
@token_required
def delete_session(current_user, session_id):
    """Delete a session and all its images"""
    try:
        session = UploadSession.query.filter_by(id=session_id, user_id=current_user.id).first()
        
        if not session:
            return jsonify({'error': 'Session not found'}), 404
        
        # Delete associated files
        for image in session.images:
            if os.path.exists(image.image_path):
                os.remove(image.image_path)
            if image.segmentation_path and os.path.exists(image.segmentation_path):
                os.remove(image.segmentation_path)
        
        db.session.delete(session)
        db.session.commit()
        
        return jsonify({'message': 'Session deleted successfully'}), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


@upload_bp.route('/images/<int:image_id>', methods=['GET'])
@token_required
def get_image(current_user, image_id):
    """Get image file"""
    try:
        image = Image.query.join(UploadSession).filter(
            Image.id == image_id,
            UploadSession.user_id == current_user.id
        ).first()
        
        if not image:
            return jsonify({'error': 'Image not found'}), 404
        
        # Return segmentation if requested, otherwise original
        image_type = request.args.get('type', 'original')
        path = image.segmentation_path if (image_type == 'segmentation' and image.segmentation_path) else image.image_path
        ext = os.path.splitext(path)[1].lower()
        mimetype = 'image/png' if ext == '.png' else 'image/jpeg'
        return send_file(path, mimetype=mimetype)
            
    except Exception as e:
        return jsonify({'error': str(e)}), 500

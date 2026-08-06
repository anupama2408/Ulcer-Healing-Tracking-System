"""
Healing tracking and progress routes
"""
from flask import Blueprint, request, jsonify

from models.database import db, Image, UploadSession, Alert
from routes.auth import token_required
from utils.analysis import analyze_healing_progress, check_alerts, generate_report_data, predict_healing_time

tracking_bp = Blueprint('tracking', __name__, url_prefix='/api')


@tracking_bp.route('/progress/<int:session_id>', methods=['GET'])
@token_required
def get_progress(current_user, session_id):
    """Get healing progress for a session"""
    try:
        session = UploadSession.query.filter_by(id=session_id, user_id=current_user.id).first()
        
        if not session:
            return jsonify({'error': 'Session not found'}), 404
        
        # Get all images for session
        images = Image.query.filter_by(session_id=session_id).order_by(Image.upload_date).all()
        
        if not images:
            return jsonify({
                'session': session.to_dict(),
                'progress': None,
                'estimated_healing_days': None,
                'message': 'No images found for this session'
            }), 200

        # Convert to data format
        images_data = []
        for img in images:
            images_data.append({
                'id': img.id,
                'upload_date': img.upload_date,
                'ulcer_area_pixels': img.ulcer_area_pixels,
                'ulcer_percentage': img.ulcer_percentage
            })
        
        # Analyze progress
        progress = analyze_healing_progress(images_data)
        
        # Predict healing time
        estimated_days = predict_healing_time(progress) if progress else None
        
        return jsonify({
            'session': session.to_dict(),
            'progress': progress,
            'estimated_healing_days': estimated_days
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@tracking_bp.route('/sessions/<int:session_id>/images', methods=['GET'])
@token_required
def get_session_images(current_user, session_id):
    """Get all images for a session (list metadata as JSON). Use this to avoid conflict with GET /api/images/<image_id> which returns file."""
    try:
        session = UploadSession.query.filter_by(id=session_id, user_id=current_user.id).first()

        if not session:
            return jsonify({'error': 'Session not found'}), 404

        images = Image.query.filter_by(session_id=session_id).order_by(Image.upload_date).all()

        return jsonify({
            'images': [img.to_dict() for img in images]
        }), 200

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@tracking_bp.route('/report/<int:session_id>', methods=['GET'])
@token_required
def get_report(current_user, session_id):
    """Generate comprehensive healing report"""
    try:
        session = UploadSession.query.filter_by(id=session_id, user_id=current_user.id).first()
        
        if not session:
            return jsonify({'error': 'Session not found'}), 404
        
        images = Image.query.filter_by(session_id=session_id).order_by(Image.upload_date).all()
        
        if not images:
            return jsonify({'error': 'No images found for this session'}), 404
        
        # Generate report
        report = generate_report_data(session, images)
        
        return jsonify(report), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@tracking_bp.route('/alerts/<int:session_id>', methods=['GET'])
@token_required
def get_alerts(current_user, session_id):
    """Get alerts for a session"""
    try:
        session = UploadSession.query.filter_by(id=session_id, user_id=current_user.id).first()
        
        if not session:
            return jsonify({'error': 'Session not found'}), 404
        
        # Get stored alerts
        alerts = Alert.query.filter_by(session_id=session_id).order_by(Alert.created_at.desc()).all()
        
        # Also check for new alerts
        images = Image.query.filter_by(session_id=session_id).order_by(Image.upload_date).all()
        
        if images:
            images_data = []
            for img in images:
                images_data.append({
                    'id': img.id,
                    'upload_date': img.upload_date,
                    'ulcer_area_pixels': img.ulcer_area_pixels,
                    'ulcer_percentage': img.ulcer_percentage
                })
            
            progress = analyze_healing_progress(images_data)
            new_alerts = check_alerts(progress)
            
            # Store new alerts in database
            for alert_data in new_alerts:
                # Check if similar alert already exists
                existing = Alert.query.filter_by(
                    session_id=session_id,
                    alert_type=alert_data['type']
                ).first()
                
                if not existing or not existing.is_read:
                    if not existing:
                        alert = Alert(
                            session_id=session_id,
                            alert_type=alert_data['type'],
                            message=alert_data['message']
                        )
                        db.session.add(alert)
            
            db.session.commit()
            
            # Refresh alerts
            alerts = Alert.query.filter_by(session_id=session_id).order_by(Alert.created_at.desc()).all()
        
        return jsonify({
            'alerts': [alert.to_dict() for alert in alerts]
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


@tracking_bp.route('/alerts/<int:alert_id>/read', methods=['PUT'])
@token_required
def mark_alert_read(current_user, alert_id):
    """Mark an alert as read"""
    try:
        alert = Alert.query.join(UploadSession).filter(
            Alert.id == alert_id,
            UploadSession.user_id == current_user.id
        ).first()
        
        if not alert:
            return jsonify({'error': 'Alert not found'}), 404
        
        alert.is_read = True
        db.session.commit()
        
        return jsonify({'message': 'Alert marked as read'}), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

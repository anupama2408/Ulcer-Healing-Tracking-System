"""
Database models for the oral ulcer tracking system
"""
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash

db = SQLAlchemy()

class User(db.Model):
    """User model for authentication"""
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    sessions = db.relationship('UploadSession', backref='user', lazy=True, cascade='all, delete-orphan')
    
    def set_password(self, password):
        """Hash and set password"""
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        """Check if password matches hash"""
        return check_password_hash(self.password_hash, password)
    
    def to_dict(self):
        """Convert to dictionary"""
        return {
            'id': self.id,
            'username': self.username,
            'email': self.email,
            'created_at': self.created_at.isoformat()
        }


class UploadSession(db.Model):
    """Tracking session for a specific ulcer"""
    __tablename__ = 'upload_sessions'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    session_name = db.Column(db.String(200), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    images = db.relationship('Image', backref='session', lazy=True, cascade='all, delete-orphan')
    alerts = db.relationship('Alert', backref='session', lazy=True, cascade='all, delete-orphan')
    
    def to_dict(self):
        """Convert to dictionary"""
        return {
            'id': self.id,
            'user_id': self.user_id,
            'session_name': self.session_name,
            'created_at': self.created_at.isoformat(),
            'image_count': len(self.images)
        }


class Image(db.Model):
    """Uploaded image with detection results"""
    __tablename__ = 'images'
    
    id = db.Column(db.Integer, primary_key=True)
    session_id = db.Column(db.Integer, db.ForeignKey('upload_sessions.id'), nullable=False)
    image_path = db.Column(db.String(500), nullable=False)
    segmentation_path = db.Column(db.String(500))  # Path to segmentation mask overlay
    upload_date = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Detection results
    ulcer_area_pixels = db.Column(db.Integer)  # Number of pixels in ulcer region
    ulcer_percentage = db.Column(db.Float)  # Percentage of image that is ulcer
    healing_score = db.Column(db.Float)  # Healing percentage compared to first image
    
    # Additional metrics
    ulcer_centroid_x = db.Column(db.Float)  # Center of ulcer (x coordinate)
    ulcer_centroid_y = db.Column(db.Float)  # Center of ulcer (y coordinate)
    
    def to_dict(self):
        """Convert to dictionary"""
        return {
            'id': self.id,
            'session_id': self.session_id,
            'image_path': self.image_path,
            'segmentation_path': self.segmentation_path,
            'upload_date': self.upload_date.isoformat(),
            'ulcer_area_pixels': self.ulcer_area_pixels,
            'ulcer_percentage': self.ulcer_percentage,
            'healing_score': self.healing_score,
            'ulcer_centroid': {
                'x': self.ulcer_centroid_x,
                'y': self.ulcer_centroid_y
            } if self.ulcer_centroid_x and self.ulcer_centroid_y else None
        }


class Alert(db.Model):
    """Alert for abnormal healing patterns"""
    __tablename__ = 'alerts'
    
    id = db.Column(db.Integer, primary_key=True)
    session_id = db.Column(db.Integer, db.ForeignKey('upload_sessions.id'), nullable=False)
    alert_type = db.Column(db.String(50), nullable=False)  # 'slow_healing', 'no_improvement', 'growth'
    message = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    is_read = db.Column(db.Boolean, default=False)
    
    def to_dict(self):
        """Convert to dictionary"""
        return {
            'id': self.id,
            'session_id': self.session_id,
            'alert_type': self.alert_type,
            'message': self.message,
            'created_at': self.created_at.isoformat(),
            'is_read': self.is_read
        }

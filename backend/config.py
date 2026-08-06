# Configuration settings for the application
import os
from datetime import timedelta

class Config:
    """Base configuration"""
    # Secret key for JWT
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'dev-secret-key-change-in-production'
    
    # Database
    BASE_DIR = os.path.abspath(os.path.dirname(os.path.dirname(__file__)))
    SQLALCHEMY_DATABASE_URI = 'sqlite:///' + os.path.join(BASE_DIR, 'database', 'ulcer_tracker.db')
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    # Upload settings
    UPLOAD_FOLDER = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'uploads')
    MAX_CONTENT_LENGTH = 10 * 1024 * 1024  # 10MB max file size
    ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg'}
    
    # Model settings
    MODEL_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'models', 'HF_UNet.pth')
    MODEL_INPUT_SIZE = 256  # HF-UNet expects 256x256 images
    
    # JWT settings
    JWT_EXPIRATION_DELTA = timedelta(hours=24)
    
    # Alert thresholds
    HEALING_THRESHOLD_DAYS = 7  # Alert if no improvement after 7 days
    HEALING_THRESHOLD_PERCENTAGE = 10  # Alert if healing < 10%
    
    @staticmethod
    def allowed_file(filename):
        """Check if file extension is allowed"""
        return '.' in filename and \
               filename.rsplit('.', 1)[1].lower() in Config.ALLOWED_EXTENSIONS

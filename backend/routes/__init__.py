# Make routes importable
from .auth import auth_bp, token_required
from .upload import upload_bp, init_model
from .tracking import tracking_bp

__all__ = ['auth_bp', 'upload_bp', 'tracking_bp', 'token_required', 'init_model']

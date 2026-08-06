from models.database import db, Image, UploadSession
from app import create_app

app = create_app()

with app.app_context():
    # Get the latest image
    img = Image.query.order_by(Image.id.desc()).first()
    if img:
        print(f"Latest image ID: {img.id}")
        print(f"Session ID: {img.session_id}")
        print(f"Area: {img.ulcer_area_pixels} px")
        print(f"Healing: {img.healing_score}%")
        print(f"Original: {img.image_path}")
        print(f"Segmentation: {img.segmentation_path}")
    else:
        print("No images found")

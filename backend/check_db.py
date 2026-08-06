from models.database import db, Image, UploadSession
from app import create_app

app = create_app()

with app.app_context():
    # Check session 2
    session = UploadSession.query.filter_by(id=2).first()
    if session:
        print(f"Session 2: {session.session_name}")
        images = Image.query.filter_by(session_id=2).order_by(Image.upload_date).all()
        print(f"Found {len(images)} images in session 2:")
        for img in images:
            print(f"  - Image ID {img.id}: Area={img.ulcer_area_pixels} px, Healing={img.healing_score}%, Date={img.upload_date}")
            print(f"    Segmentation path: {img.segmentation_path}")
    else:
        print("Session 2 not found")

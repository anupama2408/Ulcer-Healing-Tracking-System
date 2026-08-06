# 🚀 Quick Start Guide

## Run the System in 3 Steps:

### Step 1: Install Dependencies
```powershell
cd C:\Users\ASUS\.gemini\antigravity\scratch\oral-ulcer-tracker\backend
pip install -r requirements.txt
```

### Step 2: Start Backend Server
```powershell
cd C:\Users\ASUS\.gemini\antigravity\scratch\oral-ulcer-tracker\backend
python app.py
```

Server will start at `http://localhost:5000`

### Step 3: Open Frontend
**Option A:** Double-click `frontend/index.html`

**Option B:** Serve with Python:
```powershell
cd C:\Users\ASUS\.gemini\antigravity\scratch\oral-ulcer-tracker\frontend
python -m http.server 8000
```
Then open `http://localhost:8000`

---

## First Time Usage:

1. Click "Get Started Free" on landing page
2. Register with username, email, password
3. Login with your credentials
4. Create a new tracking session
5. Upload an oral ulcer image
6. View AI detection results and progress!

---

## Troubleshooting:

**Backend won't start:**
- Check Python version: `python --version` (need 3.8+)
- Install missing packages: `pip install flask torch opencv-python`

**Model loading errors:**
- Verify `models/HF_UNet.pth` exists
- Model will work with random weights if checkpoint fails

**Frontend can't connect:**
- Make sure backend is running on port 5000
- Check browser console for CORS errors
- Try using the HTTP server method instead of file://

**Upload fails:**
- Check file is JPG/PNG and < 10MB
- Verify backend console for error messages

---

## What to Test:

✅ User registration and login
✅ Create tracking session
✅ Upload image (drag-drop or click)
✅ View AI segmentation results
✅ Upload multiple images to see healing progress
✅ Check healing chart and statistics
✅ View alerts if healing is slow

---

**For full documentation, see README.md**

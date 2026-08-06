# 🏥 AI-Based Oral Ulcer Healing Tracking System

A comprehensive web-based medical monitoring system that uses the HF-UNet deep learning model to detect and track oral ulcer healing progress over time.

## 🎯 Features

- **AI-Powered Detection**: Uses state-of-the-art HF-UNet model for accurate ulcer segmentation
- **Progress Tracking**: Visual charts and metrics showing healing over time
- **Daily Monitoring**: Upload photos daily to track changes
- **Smart Alerts**: Automatic notifications for abnormal healing patterns
- **Detailed Reports**: Comprehensive healing reports for healthcare providers
- **Secure**: Encrypted storage with user authentication

## 🚀 Quick Start

### Prerequisites

- Python 3.8+
- Modern web browser (Chrome, Firefox, Edge)

### 📥 Model Download (Required)

The pre-trained model file (`HF_UNet.pth`) is too large for GitHub. Please download it from the link below and place it in the `models/` directory before running the application.

[**Download HF_UNet.pth (Google Drive)**](https://drive.google.com/file/d/1iGObNHmy874DxFxVV3EAhBFzy4_6oPsF/view?usp=sharing)

### Installation

1. **Install Python dependencies:**

```bash
cd backend
pip install -r requirements.txt
```

2. **Start the backend server:**

```bash
cd backend
python app.py
```

The server will start on `http://localhost:5000`

3. **Open the frontend:**

Open `frontend/index.html` in your web browser, or serve it with:

```bash
cd frontend
python -m http.server 8000
```

Then navigate to `http://localhost:8000`

## 📖 User Guide

### 1. Register & Login

- Visit the landing page
- Click "Get Started Free"
- Create an account with username, email, and password
- Login with your credentials

### 2. Create a Tracking Session

- From the dashboard, click "Start New Session"
- Give your session a name (e.g., "Mouth Ulcer - Feb 2026")
- This creates a new tracking session for monitoring

### 3. Upload Images

- Click "Upload Image" from the dashboard or navigation
- Select your tracking session
- Drag and drop or click to upload an oral ulcer photo
- The AI will automatically detect and analyze the ulcer

### 4. View Progress

- Click "View Progress" on any session
- See healing charts, statistics, and timeline
- View all uploaded images with metrics
- Check for any alerts or recommendations

## 🏗️ Project Structure

```
oral-ulcer-tracker/
├── backend/
│   ├── app.py                    # Flask application
│   ├── config.py                 # Configuration
│   ├── models/
│   │   ├── database.py           # Database models
│   │   └── hf_unet.py            # HF-UNet architecture
│   ├── routes/
│   │   ├── auth.py               # Authentication routes
│   │   ├── upload.py             # Image upload routes
│   │   └── tracking.py           # Progress tracking routes
│   ├── utils/
│   │   ├── preprocessing.py      # Image preprocessing
│   │   ├── inference.py          # Model inference
│   │   └── analysis.py           # Healing analysis
│   └── requirements.txt          # Python dependencies
├── frontend/
│   ├── index.html                # Landing page
│   ├── login.html                # Login page
│   ├── register.html             # Registration
│   ├── dashboard.html            # Main dashboard
│   ├── upload.html               # Image upload interface
│   ├── progress.html             # Progress visualization
│   ├── css/
│   │   └── styles.css            # Main stylesheet
│   └── js/
│       ├── auth.js               # Authentication utils
│       ├── dashboard.js          # Dashboard logic
│       ├── upload.js             # Upload functionality
│       └── charts.js             # Chart utilities
├── models/
│   └── HF_UNet.pth              # Pre-trained model
├── uploads/                      # User uploaded images
└── database/
    └── ulcer_tracker.db         # SQLite database
```

## 🔬 Technology Stack

### Backend
- **Flask**: Web framework
- **PyTorch**: Deep learning framework
- **HF-UNet**: Oral ulcer segmentation model
- **OpenCV**: Image processing
- **SQLAlchemy**: ORM for database
- **JWT**: Authentication

### Frontend
- **HTML/CSS/JavaScript**: Core web technologies
- **Chart.js**: Data visualization
- **Modern CSS**: Gradients, animations, glassmorphism

## 📊 API Endpoints

### Authentication
- `POST /api/register` - Register new user
- `POST /api/login` - User login
- `GET /api/profile` - Get user profile

### Upload & Sessions
- `POST /api/upload` - Upload and analyze image
- `GET /api/sessions` - Get all sessions
- `POST /api/sessions` - Create new session
- `DELETE /api/sessions/<id>` - Delete session

### Tracking
- `GET /api/progress/<session_id>` - Get healing progress
- `GET /api/sessions/<session_id>/images` - Get session images (JSON list)
- `GET /api/images/<image_id>?type=segmentation|original` - Get image file (use `?token=JWT` for img src)
- `GET /api/report/<session_id>` - Generate report
- `GET /api/alerts/<session_id>` - Get alerts

## 🎨 Design Principles

- **Modern Dark Theme**: Reduces eye strain, professional appearance
- **Gradients & Animations**: Smooth transitions and premium feel
- **Responsive Design**: Works on desktop, tablet, and mobile
- **Accessibility**: High contrast, clear typography

## 🔒 Security

- Password hashing with PBKDF2
- JWT token authentication
- Input validation and sanitization
- File upload restrictions (10MB max, images only)

## 📝 Model & Dataset Information

The model used in this system was trained on the **Autooral dataset** derived from the following research.

**Dataset Source & Credits:**
We gratefully acknowledge the authors of the **HF-UNet** and **Autooral dataset** for making their data available.
- **Repository**: [HF-UNet-and-Autooral-dataset](https://github.com/wurenkai/HF-UNet-and-Autooral-dataset)
- **Paper**: [Jiang, C., Wu, R., Liu, Y. et al. A high-order focus interaction model and oral ulcer dataset for oral ulcer segmentation. Sci Rep 14, 20085 (2024)](https://www.nature.com/articles/s41598-024-69125-9)

**Note:** This project utilizes the **Autooral dataset** for training custom models to detect and track oral ulcer healing.

## ⚠️ Important Notes

- This system is for **informational purposes only**
- Always consult a healthcare professional for medical advice
- If ulcer persists >14 days or shows unusual patterns, seek medical attention
- Not a replacement for professional medical diagnosis

## 🚀 Future Enhancements

- [ ] Mobile app (iOS/Android)
- [ ] Doctor portal for patient monitoring
- [ ] Medicine reminder system
- [ ] Multi-disease detection
- [ ] Voice-based symptom input
- [ ] Telemedicine integration
- [ ] Export reports to PDF

## 📄 License

This project is for academic and educational purposes.

## 🤝 Contributing

Built as part of a PDR (Project Design Report) for an AI-based healthcare monitoring system.

## 📧 Support

For issues or questions, please refer to the documentation or contact the development team.

---

**Powered by HF-UNet** | **Built with ❤️ for better oral health monitoring**

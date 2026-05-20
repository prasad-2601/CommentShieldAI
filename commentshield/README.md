# 🛡️ CommentShield AI

> **AI-powered comment moderation platform for influencers & content creators**  
> Detect toxicity, identify harmful users, and generate cyber complaint reports automatically.

![Python](https://img.shields.io/badge/Python-3.10+-blue?style=flat-square)
![Flask](https://img.shields.io/badge/Flask-3.0-green?style=flat-square)
![HuggingFace](https://img.shields.io/badge/HuggingFace-toxic--bert-orange?style=flat-square)
![SQLite](https://img.shields.io/badge/Database-SQLite-lightblue?style=flat-square)
![License](https://img.shields.io/badge/License-MIT-purple?style=flat-square)

---

## 📸 Screenshots

> _Add screenshots of your running app here_

| Landing Page | Dashboard | Analysis | Report |
|---|---|---|---|
| ![landing](screenshots/landing.png) | ![dashboard](screenshots/dashboard.png) | ![analysis](screenshots/analysis.png) | ![report](screenshots/report.png) |

---

## ✨ Features

| Feature | Description |
|---|---|
| 🧠 **AI Toxicity Detection** | Powered by `unitary/toxic-bert` — detects Toxic, Threat, Hate Speech, Harassment, Spam |
| 📊 **Analytics Dashboard** | Charts, trends, label distribution, real-time stats |
| 🔍 **Single & Bulk Analysis** | Paste comments manually or upload CSV files |
| ▶️ **YouTube Integration** | Fetch & analyze all comments from any YouTube video |
| 🚫 **Blacklist System** | Track repeat offenders with risk scores & frequency |
| 📋 **PDF Complaint Reports** | Auto-generate legal-ready cyber complaint reports |
| 🔒 **Secure Authentication** | Session-based login/register with password hashing |
| 📁 **CSV Upload** | Analyze thousands of comments in one batch |

---

## 🏗️ Project Structure

```
comment-shield-ai/
├── app.py                    # Flask application (all routes + APIs)
├── requirements.txt          # Python dependencies
├── .env.example              # Environment variable template
├── README.md
│
├── static/
│   ├── style.css             # Global design system (dark glassmorphism)
│   ├── script.js             # Auth page scripts
│   └── dashboard.js          # Dashboard + Chart.js + API calls
│
├── templates/
│   ├── index.html            # Landing page
│   ├── login.html            # Login / Register (split screen)
│   ├── dashboard.html        # Main app dashboard
│   └── report.html           # Printable complaint report
│
├── models/
│   └── toxicity_model.py     # HuggingFace pipeline wrapper
│
├── database/
│   └── comments.db           # SQLite (auto-created on first run)
│
└── reports/                  # Generated PDF reports stored here
```

---

## 🚀 Installation & Setup

### Prerequisites
- Python 3.10+
- pip
- Internet connection (for first-time model download, ~440MB)

### Step 1 — Clone the Repository
```bash
git clone https://github.com/yourusername/commentshield-ai.git
cd commentshield-ai
```

### Step 2 — Create Virtual Environment
```bash
python -m venv venv

# Windows
venv\Scripts\activate

# macOS/Linux
source venv/bin/activate
```

### Step 3 — Install Dependencies
```bash
pip install -r requirements.txt
```

### Step 4 — Configure Environment
```bash
# Copy the example env file
cp .env.example .env

# Edit .env with your values:
# SECRET_KEY=your-random-secret-key
# YOUTUBE_API_KEY=your-youtube-api-key  (optional)
```

### Step 5 — Run the Application
```bash
python app.py
```

Open your browser at: **http://localhost:5001**

> ⚠️ **First run**: The AI model (`unitary/toxic-bert`, ~440MB) will be downloaded from HuggingFace. This may take a few minutes depending on your internet speed. Subsequent runs use the cached model.

---

## 🌐 Deployment on Render

### Step 1 — Push to GitHub
```bash
git init
git add .
git commit -m "Initial commit: CommentShield AI"
git remote add origin https://github.com/yourusername/commentshield-ai.git
git push -u origin main
```

### Step 2 — Deploy on Render
1. Go to [render.com](https://render.com) and sign up/login
2. Click **"New +"** → **"Web Service"**
3. Connect your GitHub repository
4. Configure:
   - **Environment**: Python 3
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `gunicorn app:app`
5. Add Environment Variables:
   - `SECRET_KEY` → a secure random string
   - `YOUTUBE_API_KEY` → your YouTube Data API key (optional)
6. Click **"Create Web Service"**

> ⚠️ **Note**: The first deployment will take time as Render downloads the AI model. Consider using Render's persistent disk feature to cache the HuggingFace model.

---

## 🧪 API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/` | Landing page |
| `GET/POST` | `/login` | Auth: login or register |
| `GET` | `/logout` | Logout |
| `GET` | `/dashboard` | Dashboard (requires login) |
| `GET` | `/api/dashboard-stats` | Stats JSON for charts |
| `POST` | `/api/analyze` | Analyze comments (JSON) |
| `POST` | `/api/upload-csv` | Upload CSV for batch analysis |
| `GET` | `/api/blacklist` | Get all flagged users |
| `GET` | `/api/user-history/<username>` | Comments by a specific user |
| `POST` | `/api/generate-report` | Generate & download PDF report |
| `POST` | `/api/youtube` | Fetch YouTube comments |

### Example API Call
```bash
curl -X POST http://localhost:5001/api/analyze \
  -H "Content-Type: application/json" \
  -d '{"comments": [{"username": "test_user", "comment": "I hate you"}]}'
```

---

## 📊 Toxicity Labels

| Label | Description | Color |
|---|---|---|
| ✅ Safe | Clean, harmless content | Green |
| ⚠️ Toxic | General toxic language | Red |
| 🔪 Threat | Direct threats of violence | Dark Red |
| 😠 Hate Speech | Identity-based hate | Orange |
| 👊 Harassment | Targeted harassment | Amber |
| 🔗 Spam | Spam / promotional content | Blue |

---

## 🔮 Future Enhancements

- [ ] **Instagram Integration** — Analyze Instagram comments via Graph API
- [ ] **Chrome Extension** — Real-time comment flagging on any website
- [ ] **Multi-Language Detection** — Support for Hindi, Spanish, French, etc.
- [ ] **Real-Time Moderation** — WebSocket-based live comment stream analysis
- [ ] **Email Alerts** — Notify creators when toxic comments are detected
- [ ] **Auto Comment Filtering** — Automatically delete toxic comments via platform APIs
- [ ] **Severity Heatmaps** — Visual heatmap of toxicity over time
- [ ] **Team Accounts** — Multiple users managing the same channel

---

## 🛠️ Tech Stack

| Layer | Technology |
|---|---|
| **Frontend** | HTML5, CSS3 (Glassmorphism), Vanilla JavaScript, Chart.js |
| **Backend** | Python Flask |
| **AI/NLP** | HuggingFace Transformers, `unitary/toxic-bert`, PyTorch |
| **Database** | SQLite (via Python `sqlite3`) |
| **PDF** | ReportLab |
| **Deployment** | Render (+ Gunicorn), GitHub |

---

## 📄 License

This project is licensed under the **MIT License** — see [LICENSE](LICENSE) for details.

---

## 🤝 Contributing

Pull requests are welcome! For major changes, please open an issue first.

---

<div align="center">
  Made with ❤️ and 🛡️ to fight cyberbullying — <strong>CommentShield AI</strong>
</div>

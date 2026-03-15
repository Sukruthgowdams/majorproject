# 🚀 Quick Start Guide - Smart Classroom Management System

## ⚡ 5-Minute Setup

### 1. Prerequisites Check
```bash
python --version  # Should be 3.8+
```

### 2. Install Dependencies
```bash
cd c:\Users\FBXN68\Desktop\major_project\smart_classroom
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

### 3. Configure Environment
```bash
copy .env.example .env
```

**Edit `.env` and add your API keys:**
- `GROQ_API_KEY` - Get from https://console.groq.com
- `SUPABASE_URL` - Get from https://supabase.com
- `SUPABASE_KEY` - From your Supabase project settings

### 4. Setup Data
```bash
# Generate demo lectures
python scripts/demo_data.py

# Build RAG index
python backend/rag/ingest.py --source data/course_materials
```

### 5. Start Application
```powershell
# Automated startup (recommended)
powershell scripts/start_local.ps1

# OR manual startup:
# Terminal 1: python backend/main.py
# Terminal 2: streamlit run frontend/streamlit_app.py
```

### 6. Access Application
- **Frontend**: http://localhost:8501
- **API Docs**: http://localhost:8000/docs

## 🧪 Quick Test

1. Open http://localhost:8501
2. Go to **Chatbot** page
3. Ask: "What is machine learning?"
4. Verify you get an answer with sources

## 📚 Next Steps

- **Upload Materials**: Use Admin page to add your content
- **Generate Notes**: Try the Notes page
- **Create Quizzes**: Use Quiz Generator
- **View Analytics**: Check engagement metrics

## 🐛 Troubleshooting

### Backend won't start
- Check `.env` has valid API keys
- Ensure port 8000 is not in use

### Frontend errors
- Verify backend is running first
- Check API_BASE_URL in streamlit_app.py

### RAG not working
- Run ingestion script first
- Check FAISS index exists in `embeddings/`

### Database errors
- Verify Supabase credentials
- Run SQL schema from `backend/utils/supabase_client.py`

## 📖 Full Documentation

See [README.md](README.md) for complete documentation.

## 🎯 Key Commands

```bash
# Test API endpoints
python scripts/test_endpoints.py

# Demo agents
python scripts/agent_demo.py

# Seed database
python scripts/seed_supabase.py

# Docker deployment
docker-compose up -d
```

---

**Need Help?** Check the [walkthrough.md](C:\Users\FBXN68\.gemini\antigravity\brain\9a83b32a-8e8f-4220-8079-d3a76c0fb616\walkthrough.md) for detailed guidance.

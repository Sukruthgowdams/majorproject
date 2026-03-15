# 🎓 Smart Classroom Management System

> An AI-powered classroom management platform using multi-agent architecture and Retrieval-Augmented Generation (RAG)

[![Python](https://img.shields.io/badge/Python-3.8+-blue.svg)](https://www.python.org/downloads/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.109+-green.svg)](https://fastapi.tiangolo.com/)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.30+-red.svg)](https://streamlit.io/)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

## 📋 Table of Contents

- [Overview](#overview)
- [Features](#features)
- [Architecture](#architecture)
- [Installation](#installation)
- [Configuration](#configuration)
- [Usage](#usage)
- [API Documentation](#api-documentation)
- [Project Structure](#project-structure)
- [Development](#development)
- [Deployment](#deployment)
- [Contributing](#contributing)
- [License](#license)

## 🌟 Overview

The Smart Classroom Management System revolutionizes educational engagement by leveraging cutting-edge AI technologies. Built with a sophisticated multi-agent architecture, it provides real-time assistance, automated content generation, and comprehensive analytics for modern classrooms.

### Key Technologies

- **Multi-Agent System**: 5 specialized AI agents orchestrated by an intelligent router
- **RAG Pipeline**: FAISS vector store with Nomic embeddings for contextual Q&A
- **LLM Integration**: Groq API with Llama 3.1 (OpenAI fallback)
- **Backend**: FastAPI with Python
- **Frontend**: Streamlit for intuitive UI
- **Database**: Supabase for persistent storage

## ✨ Features

### 🤖 AI Teaching Assistant
- **Real-time Q&A**: Students get instant answers using RAG technology
- **Source Attribution**: Every answer includes references to course materials
- **Confidence Scoring**: Transparency in answer reliability

### 📝 Smart Note Generation
- **Automated Structuring**: Convert raw content into organized notes
- **Multiple Styles**: Structured, bullet-point, or detailed formats
- **Key Takeaways**: Automatic extraction of main points

### 📊 Quiz Generation
- **Multiple Question Types**: MCQ, fill-in-the-blank, short answer
- **Customizable Difficulty**: Easy, medium, hard levels
- **Instant Creation**: Generate assessments in seconds

### 📈 Engagement Analytics
- **Real-time Tracking**: Monitor student interactions
- **Personalized Insights**: Strengths and improvement areas
- **Visual Dashboards**: Interactive charts with Plotly

### 📋 Session Summaries
- **Automatic Recaps**: Summarize learning sessions
- **Action Items**: Suggested next steps
- **Progress Tracking**: Historical session data

## 🏗️ Architecture

![Architecture Diagram](docs/architecture_diagram.png)

### Multi-Agent System

1. **Orchestrator**: Routes requests to appropriate agents using LLM-based decision making
2. **Note Agent**: Generates structured notes from course materials
3. **Doubt Agent**: Answers questions using RAG pipeline
4. **Quiz Agent**: Creates customized assessments
5. **Summary Agent**: Generates session summaries
6. **Engagement Agent**: Tracks and analyzes student activity

### Data Flow

```
User → Streamlit UI → FastAPI → Orchestrator → Specialized Agent → LLM/RAG → Database
```

## 🚀 Installation

### Prerequisites

- Python 3.8 or higher
- pip package manager
- Git

### Quick Start

1. **Clone the repository**
```bash
git clone https://github.com/yourusername/smart_classroom.git
cd smart_classroom
```

2. **Create virtual environment**
```bash
python -m venv venv

# On Windows
venv\Scripts\activate

# On Linux/Mac
source venv/bin/activate
```

3. **Install dependencies**
```bash
pip install -r requirements.txt
```

4. **Set up environment variables**
```bash
# Copy example environment file
cp .env.example .env

# Edit .env with your API keys
# Required: GROQ_API_KEY, SUPABASE_URL, SUPABASE_KEY
```

5. **Generate demo data**
```bash
python scripts/demo_data.py
```

6. **Ingest course materials**
```bash
python backend/rag/ingest.py --source data/course_materials
```

7. **Start the application**
```bash
# On Windows
powershell scripts/start_local.ps1

# On Linux/Mac
bash scripts/start_local.sh
```

The application will be available at:
- **Frontend**: http://localhost:8501
- **Backend API**: http://localhost:8000
- **API Docs**: http://localhost:8000/docs

## ⚙️ Configuration

### Environment Variables

Create a `.env` file with the following variables:

```env
# LLM API Keys
GROQ_API_KEY=your-groq-api-key
OPENAI_API_KEY=your-openai-key  # Optional fallback

# Supabase Configuration
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_KEY=your-supabase-key
SUPABASE_ANON_KEY=your-anon-key

# API Security
API_TOKEN=your-secure-token

# Application Settings
ENVIRONMENT=development
DEBUG=true
LOG_LEVEL=INFO

# RAG Configuration
CHUNK_SIZE=800
CHUNK_OVERLAP=100
LLM_MODEL=llama-3.1-70b-versatile
LLM_TEMPERATURE=0.7
```

### Supabase Setup

1. Create a Supabase project at https://supabase.com
2. Run the SQL schema from `backend/utils/supabase_client.py` comments
3. Copy your project URL and keys to `.env`
4. (Optional) Seed with sample data:
```bash
python scripts/seed_supabase.py
```

## 📖 Usage

### For Students

1. **Ask Questions**: Navigate to the Chatbot page and ask any course-related question
2. **View Notes**: Access generated notes in the Notes section
3. **Take Quizzes**: Practice with AI-generated quizzes
4. **Track Progress**: View your engagement analytics

### For Educators

1. **Upload Materials**: Use the Admin panel to upload course content
2. **Generate Resources**: Create notes and quizzes automatically
3. **Monitor Engagement**: Track student activity and performance
4. **Review Summaries**: Get session recaps and insights

### API Usage

```python
import requests

API_BASE = "http://localhost:8000/api/v1"
HEADERS = {"x-api-token": "your-token"}

# Ask a question
response = requests.post(
    f"{API_BASE}/ask_ai",
    json={"question": "What is machine learning?"},
    headers=HEADERS
)

# Generate notes
response = requests.post(
    f"{API_BASE}/generate_notes",
    json={"content": "Your lecture content here", "style": "structured"},
    headers=HEADERS
)

# Create quiz
response = requests.post(
    f"{API_BASE}/generate_quiz",
    json={"topic": "Python", "num_questions": 5, "difficulty": "medium"},
    headers=HEADERS
)
```

## 📚 API Documentation

Once the backend is running, access the interactive API documentation at:

- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

### Main Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/v1/health` | GET | Health check |
| `/api/v1/upload_material` | POST | Upload course materials |
| `/api/v1/generate_notes` | POST | Generate structured notes |
| `/api/v1/ask_ai` | POST | Ask questions (RAG) |
| `/api/v1/generate_quiz` | POST | Create quizzes |
| `/api/v1/track_engagement` | POST | Log engagement events |
| `/api/v1/summary/{session_id}` | GET | Get session summary |
| `/api/v1/notes` | GET | List all notes |
| `/api/v1/quizzes` | GET | List all quizzes |

## 📁 Project Structure

```
smart_classroom/
├── backend/
│   ├── main.py                 # FastAPI application
│   ├── api/
│   │   └── routes.py          # API endpoints
│   ├── agents/
│   │   ├── orchestrator.py    # Agent coordinator
│   │   ├── note_agent.py      # Note generation
│   │   ├── doubt_agent.py     # Q&A with RAG
│   │   ├── quiz_agent.py      # Quiz creation
│   │   ├── summary_agent.py   # Session summaries
│   │   ├── engagement_agent.py # Analytics
│   │   └── prompt_templates.py # LLM prompts
│   ├── rag/
│   │   ├── ingest.py          # Document ingestion
│   │   └── rag_qa.py          # RAG pipeline
│   ├── utils/
│   │   └── supabase_client.py # Database client
│   ├── models/
│   │   └── schemas.py         # Pydantic models
│   └── config/
│       └── settings.py        # Configuration
├── frontend/
│   ├── streamlit_app.py       # Main application
│   └── pages/
│       ├── chatbot.py         # AI assistant
│       ├── notes.py           # Notes viewer
│       ├── quizzes.py         # Quiz interface
│       └── analytics.py       # Dashboards
├── scripts/
│   ├── demo_data.py           # Generate sample data
│   ├── start_local.sh         # Startup script (Linux/Mac)
│   ├── start_local.ps1        # Startup script (Windows)
│   ├── agent_demo.py          # Agent demonstrations
│   ├── seed_supabase.py       # Database seeding
│   └── test_endpoints.py      # API tests
├── docs/
│   ├── architecture_diagram.png
│   ├── optimizations.md       # Performance guide
│   └── presentation_script.txt # Viva script
├── data/
│   └── course_materials/      # Course content
├── embeddings/                # FAISS index
├── requirements.txt
├── .env.example
├── Dockerfile
├── docker-compose.yml
└── README.md
```

## 🛠️ Development

### Running Tests

```bash
# Test all API endpoints
python scripts/test_endpoints.py

# Demo agent functionality
python scripts/agent_demo.py
```

### Adding New Agents

1. Create agent file in `backend/agents/`
2. Implement `handle(input_data)` method
3. Register in `orchestrator.py`
4. Add routing logic in prompt templates

### Extending RAG Pipeline

```python
# Add custom document loader
from langchain.document_loaders import CustomLoader

# Modify backend/rag/ingest.py
loader = CustomLoader(file_path)
documents = loader.load()
```

## 🐳 Deployment

### Docker

```bash
# Build image
docker build -t smart-classroom-backend .

# Run container
docker run -p 8000:8000 --env-file .env smart-classroom-backend
```

### Docker Compose

```bash
# Start all services
docker-compose up -d

# View logs
docker-compose logs -f

# Stop services
docker-compose down
```

### Kubernetes

See `docs/optimizations.md` for Kubernetes deployment configuration.

## 🤝 Contributing

Contributions are welcome! Please follow these steps:

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/AmazingFeature`)
3. Commit your changes (`git commit -m 'Add some AmazingFeature'`)
4. Push to the branch (`git push origin feature/AmazingFeature`)
5. Open a Pull Request

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- **LangChain**: For LLM application framework
- **Groq**: For fast LLM inference
- **Supabase**: For backend infrastructure
- **Streamlit**: For rapid UI development
- **FastAPI**: For modern API framework

## 📞 Support

For questions or issues:
- Open an issue on GitHub
- Email: support@smartclassroom.ai
- Documentation: [docs/](docs/)

## 🗺️ Roadmap

- [ ] Multi-modal support (images, videos)
- [ ] Real-time collaboration features
- [ ] LMS integration (Canvas, Moodle)
- [ ] Mobile application
- [ ] Advanced analytics with ML predictions
- [ ] Multilingual support

---

**Built with ❤️ for better education**

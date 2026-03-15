#!/bin/bash

# Smart Classroom Management System - Local Startup Script
# This script starts both the backend and frontend services

echo "========================================="
echo "🎓 Smart Classroom Management System"
echo "========================================="
echo ""

# Check if Python is installed
if ! command -v python &> /dev/null; then
    echo "❌ Python is not installed. Please install Python 3.8 or higher."
    exit 1
fi

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo "📦 Creating virtual environment..."
    python -m venv venv
fi

# Activate virtual environment
echo "🔧 Activating virtual environment..."
source venv/bin/activate || source venv/Scripts/activate

# Install dependencies if needed
if [ ! -f "venv/.installed" ]; then
    echo "📥 Installing dependencies..."
    pip install -r requirements.txt
    touch venv/.installed
fi

# Check if .env file exists
if [ ! -f ".env" ]; then
    echo "⚠️  No .env file found. Copying from .env.example..."
    cp .env.example .env
    echo "⚠️  Please edit .env file with your API keys before continuing."
    echo "Press Enter to continue or Ctrl+C to exit..."
    read
fi

# Create demo data if not exists
if [ ! -d "data/course_materials" ] || [ -z "$(ls -A data/course_materials)" ]; then
    echo "📚 Generating demo data..."
    python scripts/demo_data.py
fi

# Check if FAISS index exists
if [ ! -d "embeddings/faiss_index" ]; then
    echo "🔍 FAISS index not found. Running ingestion..."
    python backend/rag/ingest.py --source data/course_materials
fi

echo ""
echo "========================================="
echo "🚀 Starting Services..."
echo "========================================="
echo ""

# Start backend in background
echo "🔧 Starting Backend (FastAPI)..."
python backend/main.py &
BACKEND_PID=$!

# Wait for backend to start
echo "⏳ Waiting for backend to initialize..."
sleep 5

# Start frontend
echo "🎨 Starting Frontend (Streamlit)..."
streamlit run frontend/streamlit_app.py &
FRONTEND_PID=$!

echo ""
echo "========================================="
echo "✅ Services Started!"
echo "========================================="
echo ""
echo "📍 Backend API: http://localhost:8000"
echo "📍 API Docs: http://localhost:8000/docs"
echo "📍 Frontend: http://localhost:8501"
echo ""
echo "Press Ctrl+C to stop all services"
echo ""

# Wait for user interrupt
trap "echo ''; echo '🛑 Stopping services...'; kill $BACKEND_PID $FRONTEND_PID; exit" INT
wait

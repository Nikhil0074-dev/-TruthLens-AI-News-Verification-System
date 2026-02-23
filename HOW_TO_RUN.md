# TruthLens - How to Run

## Option 1: Docker Compose (Recommended)

```
bash
# Navigate to project directory
cd C:/Users/dell/Desktop/ai-news-verification

# Start all services (PostgreSQL, Redis, Backend, Frontend)
docker-compose up -d

# View logs
docker-compose logs -f

# Stop services
docker-compose down
```

**Access:**
- Frontend: http://localhost:5173
- Backend API: http://localhost:8000
- API Docs: http://localhost:8000/docs

---

## Option 2: Manual Setup

### Prerequisites:
- Python 3.11+
- Node.js 20+
- PostgreSQL 15+
- Redis 7+

### Backend Setup:

```
bash
cd C:/Users/dell/Desktop/ai-news-verification/backend

# Create virtual environment
python -m venv venv

# Activate (Windows)
venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

**Create .env file:**
```
DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/truthlens
REDIS_URL=redis://localhost:6379/0
GEMINI_API_KEY=your_gemini_api_key_here
BRAVE_API_KEY=your_brave_api_key_here
NEWS_API_KEY=your_news_api_key_here
SECRET_KEY=dev-secret-key
DEBUG=true
```

**Run backend:**
```
bash
uvicorn app.main:app --reload
```

### Frontend Setup:

```
bash
cd C:/Users/dell/Desktop/ai-news-verification/frontend

# Install dependencies
npm install

# Run development server
npm run dev
```

---

## Quick Test (Without API Keys)

The system works without API keys using rule-based fallbacks.

### Test with curl:
```
bash
curl -X POST http://localhost:8000/api/v1/claims/quick-verify -H "Content-Type: application/json" -d "{\"text\": \"Scientists find cure for cancer\"}"
```

### Health Check:
```
bash
curl http://localhost:8000/health
```

---

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | /api/v1/claims/quick-verify | Quick claim verification |
| POST | /api/v1/claims | Submit claim for full analysis |
| GET | /api/v1/claims/{id} | Get claim result |
| GET | /api/v1/claims | List all claims |
| GET | /health | Health check |

---

## Required API Keys

Get free API keys from:
- **Gemini**: https://makersuite.google.com/app/apikey
- **Brave Search**: https://brave.com/search/api/
- **News API**: https://newsapi.org/register

Note: System works without API keys using rule-based fallbacks, but LLM features will be limited.

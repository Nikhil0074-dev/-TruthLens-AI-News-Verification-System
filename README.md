# TruthLens - AI News Verification System

A production-ready AI-powered news verification system that detects misinformation using multi-stage evidence-based reasoning.

![TruthLens](https://img.shields.io/badge/TruthLens-AI%20News%20Verification-brightgreen)

##  Features

- **Claim Deconstruction**: Extract entities, claim type, and urgency level
- **Smart Query Generation**: Generate optimized search queries for evidence gathering
- **Multi-Source Search**: Search across Brave, News API, and fallback providers
- **Web Scraping**: Extract content and metadata from news sources
- **Stance Detection**: Determine if evidence supports, refutes, or is neutral
- **Credibility Scoring**: Score sources using a weighted trust map
- **Sentiment Analysis**: Detect emotional language and bias
- **LLM Verdict Generation**: Generate explainable verdicts with confidence scores

##  Requirements

### Backend
- Python 3.11+
- PostgreSQL 15+
- Redis 7+
- Gemini API Key (for LLM)
- Brave Search API Key (optional)
- News API Key (optional)

### Frontend
- Node.js 20+
- npm

##  Installation

### Option 1: Docker Compose (Recommended)

```
bash
# Clone the repository
cd ai-news-verification

# Copy environment file
cp backend/.env.example backend/.env

# Edit .env with your API keys
nano backend/.env

# Start all services
docker-compose up -d
```

### Option 2: Manual Setup

#### Backend

```
bash
cd backend

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Copy environment file
cp .env.example .env

# Edit .env with your API keys
nano .env

# Run the server
uvicorn app.main:app --reload
```

#### Frontend

```
bash
cd frontend

# Install dependencies
npm install

# Run development server
npm run dev
```

##  Configuration

### Environment Variables

| Variable | Description | Required |
|----------|-------------|----------|
| `DATABASE_URL` | PostgreSQL connection string | Yes |
| `REDIS_URL` | Redis connection string | Yes |
| `GEMINI_API_KEY` | Google Gemini API key | Yes* |
| `BRAVE_API_KEY` | Brave Search API key | No |
| `NEWS_API_KEY` | News API key | No |
| `SECRET_KEY` | Application secret key | Yes |

*Required for LLM-based extraction and verdict generation. Falls back to rule-based methods if not provided.

### API Keys Setup

1. **Gemini API**: Get it from [Google AI Studio](https://makersuite.google.com/app/apikey)
2. **Brave Search**: Get it from [Brave API](https://brave.com/search/api/)
3. **News API**: Get it from [NewsAPI.org](https://newsapi.org/register)

##  API Endpoints

### Claim Verification

```bash
# Quick verify (single request)
POST /api/v1/claims/quick-verify
Content-Type: application/json

{
  "text": "Scientists find cure for all cancers in blueberries"
}
```

### Full Analysis

```
bash
# Submit claim for full analysis
POST /api/v1/claims
Content-Type: application/json

{
  "text": "Your claim here"
}

# Get claim status
GET /api/v1/claims/{claim_id}

# List all claims
GET /api/v1/claims
```

### Health Check

```
bash
GET /api/v1/health
```

##  Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                        Frontend (React)                     │
│                  http://localhost:5173                      │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                       Backend (FastAPI)                     │
│                    http://localhost:8000                    │
├─────────────────────────────────────────────────────────────┤
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐       │
│  │   Claim      │  │    Query     │  │    Search    │       │
│  │  Extractor   │  │  Generator   │  │   Service    │       │ 
│  └──────────────┘  └──────────────┘  └──────────────┘       │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐       │
│  │   Scraper    │  │    Stance    │  │  Credibility │       │
│  │   Service    │  │   Detector   │  │   Scoring    │       │
│  └──────────────┘  └──────────────┘  └──────────────┘       │
│  ┌──────────────┐  ┌──────────────┐                         │
│  │  Sentiment   │  │    Verdict   │                         │
│  │  Analysis    │  │    Engine    │                         │
│  └──────────────┘  └──────────────┘                         │
└─────────────────────────────────────────────────────────────┘
                              │
         ┌────────────────────┼────────────────────┐
         ▼                    ▼                    ▼
┌──────────────┐    ┌──────────────┐    ┌──────────────┐
│  PostgreSQL  │    │    Redis     │    │   External   │
│   Database   │    │    Cache     │    │     APIs     │
└──────────────┘    └──────────────┘    └──────────────┘
                                           - Gemini
                                           - Brave Search
                                           - News API
```

##  Database Schema

- **claims**: Store submitted claims
- **evidence**: Store collected evidence
- **verdicts**: Store verification results
- **users**: User authentication (future)

##  Security

- JWT-based authentication (planned)
- Rate limiting
- CORS protection
- SQL injection prevention
- Environment variable secret storage

##  Deployment

### Production with Docker

```
bash
# Build and start
docker-compose -f docker-compose.yml up -d --build

# View logs
docker-compose logs -f

# Stop
docker-compose down
```

### Environment-Specific Deployment

For production, update `docker-compose.yml` with:
- Production database (Cloud SQL, RDS, etc.)
- Production Redis (ElastiCache, etc.)
- Environment-specific API keys
- SSL/TLS certificates

##  Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Submit a pull request

##  License

MIT License

##  Acknowledgments

- Built with FastAPI, React, and Gemini LLM
- Inspired by fact-checking organizations like Snopes and PolitiFact

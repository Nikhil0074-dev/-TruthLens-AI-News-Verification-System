# TruthLens - AI News Verification System

## Project Overview
- **Project Name**: TruthLens
- **Type**: AI-powered news verification system
- **Core Functionality**: Detect misinformation by verifying claims using real-time web evidence and AI reasoning
- **Target Users**: Journalists, students, researchers, media watchdogs, general public

## Technology Stack
- **Backend**: Python FastAPI
- **Frontend**: React with TypeScript
- **Database**: PostgreSQL with async support
- **LLM**: Gemini 1.5 Flash (configurable)
- **Search**: Brave Search API
- **News Sources**: NewsAPI.ai
- **Async Processing**: asyncio

## Core Features

### Phase 1: Core Verification Pipeline
1. **Claim Deconstruction**: Extract entities, claim type, urgency level
2. **Search Query Generation**: Generate 3-5 optimized search queries
3. **Cross-Referencing Layer**: Fact-check sites + primary source search
4. **Evidence Extraction**: Scrape article text, extract metadata
5. **Evidence Scoring**: Weight by credibility, stance, recency, sentiment
6. **Verdict Classification**: True/False/Misleading/Unverified with confidence

### Phase 2: NLP & Intelligence
- Stance Detection (Support/Refute/Neutral)
- Source Credibility Scoring (Trust Map)
- Sentiment & Emotional Language Detection
- Timestamp Verification

### Phase 3: API Endpoints
- POST /analyze-claim - Submit claim for verification
- GET /claim/{id} - Get verification result
- GET /claims - List all claims
- GET /health - Health check

## Database Schema

### Tables
1. **users** - User authentication
2. **claims** - Claim submissions
3. **evidence** - Collected evidence
4. **verdicts** - Verification results
5. **source_trust_map** - Domain credibility scores

## Acceptance Criteria
- Response time < 10 seconds
- Verification accuracy > 85%
- Support for multiple claim types
- Transparent evidence display
- Confidence scoring (0-100%)

# APOS Setup Guide

## Table of Contents
1. [Prerequisites](#prerequisites)
2. [Environment Configuration](#environment-configuration)
3. [Docker Orchestration](#docker-orchestration)
4. [Database Initialization](#database-initialization)
5. [Runtime Procedures](#runtime-procedures)

---

## Prerequisites

### System Requirements
- **OS**: Linux (Ubuntu 22.04+), macOS, or Windows with WSL2
- **RAM**: Minimum 16GB (32GB recommended for AI workloads)
- **Storage**: 50GB+ available space
- **Docker**: Docker 24.0+ with Docker Compose v2

### Required Software
```bash
# Install Docker
curl -fsSL https://get.docker.com | sh
sudo usermod -aG docker $USER

# Install Docker Compose
sudo apt install docker-compose-v2

# Verify installations
docker --version
docker compose version

# Install Git (if not present)
sudo apt install git
```

### API Keys Required
Before starting, obtain API keys for:
- [ ] **Supabase** - Storage bucket for media assets
- [ ] **Flux API** - Cloud fallback for image generation
- [ ] **TikTok API** - TikTok marketing API
- [ ] **Meta (Instagram/Facebook)** - Graph API access
- [ ] **X (Twitter)** - API v2 access
- [ ] **YouTube** - Data API v3
- [ ] **OnlyFans API** - Creator API access
- [ ] **ElevenLabs** - Voice synthesis

---

## Environment Configuration

### 1. Clone the Repository
```bash
git clone https://github.com/your-org/apos.git
cd apos
```

### 2. Copy Environment Template
```bash
cp .env.example .env
```

### 3. Configure Environment Variables
Edit `.env` with your values:

```bash
# =============================================================================
# DATABASE - PostgreSQL 17 with pgvector
# =============================================================================
POSTGRES_DB=apos
POSTGRES_USER=apos_user
POSTGRES_PASSWORD=secure_password_here
DATABASE_URL=postgresql://apos_user:secure_password_here@localhost:5432/apos

# =============================================================================
# REDIS STACK - Semantic Caching
# =============================================================================
REDIS_URL=redis://localhost:6379/0

# =============================================================================
# AUTHENTICATION
# =============================================================================
JWT_SECRET=your-super-secret-jwt-key-min-32-chars

# =============================================================================
# COMFYUI - Local Media Generation
# =============================================================================
COMFYUI_ENDPOINT=http://localhost:8188
COMFYUI_TIMEOUT=30

# =============================================================================
# CLOUD MEDIA - Flux API Fallback
# =============================================================================
FLUX_API_KEY=your_flux_api_key
FLUX_ENDPOINT=https://api.bfl.ml/v1/flux-dev

# =============================================================================
# STORAGE - Supabase
# =============================================================================
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_KEY=your_supabase_anon_key
SUPABASE_STORAGE_BUCKET=apos-assets

# =============================================================================
# A2A REGISTRY KEYS
# =============================================================================
AGENTVERSE_API_KEY=
AAIF_API_KEY=
```

### 4. Generate JWT Secret
```bash
# Generate a secure JWT secret
python3 -c "import secrets; print(secrets.token_urlsafe(32))"
```

---

## Docker Orchestration

### Starting the Stack

#### Option 1: Full Stack (Recommended)
```bash
# Start all services
docker compose up -d

# View logs
docker compose logs -f

# Check service status
docker compose ps
```

#### Option 2: Individual Services
```bash
# Start only database and cache
docker compose up -d postgres redis

# Start backend only
docker compose up -d apos-api

# Start frontend only
docker compose up -d apos-pwa

# Start ComfyUI (requires GPU)
docker compose up -d comfyui
```

### Service Endpoints
| Service | URL | Purpose |
|---------|-----|---------|
| API | http://localhost:8000 | FastAPI backend |
| API Docs | http://localhost:8000/api/docs | Swagger documentation |
| PWA | http://localhost:3000 | Next.js dashboard |
| ComfyUI | http://localhost:8188 | Local image generation |
| PostgreSQL | localhost:5432 | Database |
| Redis | localhost:6379 | Cache |
| Redis Insight | http://localhost:8001 | Redis GUI |

### Stopping the Stack
```bash
# Stop all services
docker compose down

# Stop and remove volumes (full reset)
docker compose down -v

# Stop and remove images
docker compose down --rmi all
```

---

## Database Initialization

### Automatic Initialization
The database automatically initializes on first startup using Docker volume persistence.

### Manual Initialization (Optional)
```bash
# Connect to PostgreSQL
docker exec -it apos-postgres psql -U apos_user -d apos

# Create extensions
CREATE EXTENSION IF NOT EXISTS vector;
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

# Verify pgvector
SELECT * FROM pg_extension WHERE extname = 'vector';
```

### Running Migrations
```bash
# Apply Alembic migrations
docker exec -it apos-api alembic upgrade head

# Create a new migration
docker exec -it apos-api alembic revision --autogenerate -m "add new table"

# Check migration status
docker exec -it apos-api alembic current
```

### Seed Data
```bash
# Seed initial personas and settings
docker exec -it apos-api python -m scripts.seed_data
```

---

## Runtime Procedures

### Development Workflow

#### 1. Start Development Environment
```bash
# Start core services only
docker compose up -d postgres redis

# Run backend locally (hot reload)
cd backend
pip install -r requirements.txt
uvicorn main:app --reload --port 8000

# Run frontend locally (hot reload)
cd frontend
npm install
npm run dev
```

#### 2. Access Services
- API: http://localhost:8000
- Frontend: http://localhost:3000
- API Docs: http://localhost:8000/api/docs

### Production Deployment

#### 1. Build Images
```bash
# Build all images
docker compose build

# Build specific image
docker compose build apos-api
docker compose build apos-pwa
```

#### 2. Deploy
```bash
# Deploy with production settings
docker compose -f docker-compose.yml up -d --build

# Check deployment status
docker compose ps
docker compose logs -f apos-api
```

### Health Checks

#### API Health
```bash
curl http://localhost:8000/health
curl http://localhost:8000/health/deep
```

#### Database Health
```bash
docker exec -it apos-postgres pg_isready -U apos_user
```

#### Redis Health
```bash
docker exec -it apos-redis redis-cli ping
```

### Backup and Restore

#### Backup Database
```bash
# Create backup
docker exec -it apos-postgres pg_dump -U apos_user apos > backup_$(date +%Y%m%d).sql

# Restore from backup
docker exec -i apos-postgres psql -U apos_user apos < backup_20260101.sql
```

#### Backup Volumes
```bash
# Backup PostgreSQL volume
docker run --rm -v apos_postgres-data:/data -v $(pwd):/backup ubuntu tar czf /backup/postgres_backup.tar.gz /data

# Restore PostgreSQL volume
docker run --rm -v apos_postgres-data:/data -v $(pwd):/backup ubuntu tar xzf /backup/postgres_backup.tar.gz -C /
```

### Troubleshooting

#### Common Issues

**Port Already in Use**
```bash
# Find process using port
sudo lsof -i :8000

# Kill process
kill -9 <PID>
```

**Database Connection Failed**
```bash
# Check PostgreSQL logs
docker compose logs postgres

# Verify database URL
echo $DATABASE_URL
```

**Redis Connection Failed**
```bash
# Check Redis logs
docker compose logs redis

# Test connection
docker exec -it apos-redis redis-cli ping
```

**Out of Memory**
```bash
# Check Docker resource usage
docker stats

# Increase Docker memory in Docker Desktop settings
```

#### View Logs
```bash
# All services
docker compose logs -f

# Specific service
docker compose logs -f apos-api
docker compose logs -f apos-pwa

# Last 100 lines
docker compose logs --tail=100 apos-api
```

---

## Next Steps

After setup, proceed to [TECH_DOCUMENTATION.md](TECH_DOCUMENTATION.md) for:
- Architecture details
- API reference
- Data models
- Deployment considerations

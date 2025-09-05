# API Status Dashboard

A comprehensive monitoring system for tracking API model performance metrics, built according to the specifications in CLAUDE.md.

## Features

- **Real-time Monitoring**: Track model performance across different groups/providers
- **Multiple Model Types**: Support for text models (TPS focus) and media models (duration focus)
- **30-minute Aggregation**: Automated data collection and aggregation every 30 minutes
- **Status Classification**: Automatic status evaluation (OK/Degraded/Incident) based on configurable thresholds
- **Time Series Visualization**: Interactive charts showing performance over time
- **Admin Interface**: Configuration management for models, groups, thresholds, and data sources
- **Data Export**: CSV export functionality for analysis
- **No Data Handling**: Intelligent copying of previous snapshots when no new data is available

## Architecture

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Remote MySQL  │    │   Aggregator    │    │  Local Database │
│  (oneapi.logs)  │◄───│    Service      │───►│   (snapshots)   │
└─────────────────┘    └─────────────────┘    └─────────────────┘
                                                       │
┌─────────────────┐    ┌─────────────────┐            │
│    Frontend     │◄───│   API Service   │◄───────────┘
│   (Next.js)     │    │   (FastAPI)     │
└─────────────────┘    └─────────────────┘
```

## Quick Start

### Prerequisites

- Docker and Docker Compose
- Access to a MySQL database with `oneapi.logs` table

### 1. Clone and Configure

```bash
git clone <repository>
cd status-dashboard
cp .env.example .env
```

### 2. Configure Environment

Edit `.env` file with your settings. Here are all available environment variables:

```env
# Local Database Configuration
DATABASE_URL=mysql+pymysql://user:password@localhost:3306/statusdb  # Complete database URL (alternative to individual DB_* vars)
DB_ROOT_PASSWORD=status_root_pwd    # MySQL root password for Docker container
DB_NAME=statusdb                    # Local database name
DB_USER=statususer                  # Local database user
DB_PASSWORD=status_pwd              # Local database password
DB_PORT=3307                        # Local database port (external)

# Remote Database (oneapi.logs) - Source data
REMOTE_DB_HOST=localhost            # Remote MySQL host
REMOTE_DB_PORT=3306                 # Remote MySQL port
REMOTE_DB_NAME=oneapi               # Remote database name
REMOTE_DB_USER=readonly             # Remote database user (should have read-only access)
REMOTE_DB_PASSWORD=password         # Remote database password

# JWT Authentication
JWT_SECRET_KEY=your-secret-key-change-in-production-please  # JWT signing key (CHANGE IN PRODUCTION!)
JWT_ALGORITHM=HS256                 # JWT algorithm
JWT_EXPIRE_MINUTES=30               # JWT token expiration time

# Admin User Configuration
DEFAULT_ADMIN_USERNAME=admin        # Default admin username
DEFAULT_ADMIN_PASSWORD=admin123     # Default admin password (CHANGE IN PRODUCTION!)

# Service Ports
API_PORT=8000                       # Backend API service port
FRONTEND_PORT=3000                  # Frontend service port
HTTP_PORT=80                        # Nginx HTTP port
HTTPS_PORT=443                      # Nginx HTTPS port

# Aggregator Configuration
AGG_WINDOW_MINUTES=30               # Aggregation window size in minutes
USE_TIME_UNIT=ms                    # Time unit in source data ('ms' or 's')

# Application Configuration
PUBLIC_BASE_URL=http://localhost:8000    # Public API base URL
CORS_ORIGINS=["http://localhost:3000"]   # Allowed CORS origins (JSON array format)
```

**Important Security Notes:**
- Change `JWT_SECRET_KEY` to a strong, unique value in production
- Change `DEFAULT_ADMIN_PASSWORD` immediately after first login
- Use strong passwords for all database connections
- Restrict `REMOTE_DB_USER` to read-only permissions on the logs table

### 3. Start Services

```bash
docker-compose up -d
```

### 4. Access the Dashboard

- **User Dashboard**: http://localhost (or configured port)
- **Admin Interface**: http://localhost/admin (default: admin/admin123)
- **API Documentation**: http://localhost:8000/docs

## Data Source Requirements

Your remote MySQL database should have a `logs` table with these fields:

```sql
CREATE TABLE logs (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    model_name VARCHAR(128) NOT NULL,
    token_group VARCHAR(128),
    prompt_tokens BIGINT,
    completion_tokens BIGINT,
    use_time BIGINT,  -- milliseconds or seconds
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    -- Optional fields for success tracking:
    is_success BOOLEAN,
    http_code INT,
    error_code VARCHAR(64)
);
```

## Configuration

### 1. Admin Access

1. Go to http://localhost/admin
2. Login with default credentials (admin/admin123)
3. Configure models, groups, and thresholds

### 2. Models and Groups

- **Models**: Define the AI models you want to monitor (e.g., gpt-4o, claude-3-5)
- **Groups**: Define providers/configurations (e.g., azure, openai, default)
- **Mappings**: Associate models with groups

### 3. Thresholds

Configure alert thresholds for different metrics:
- **Text Models**: TPS (tokens/second), success rate
- **Media Models**: Duration (milliseconds), success rate

### 4. Data Sources

Configure connections to remote databases containing the raw logs.

## Manual Operations

### Run Manual Aggregation

```bash
# Aggregate current window
docker-compose exec aggregator python main.py manual

# Aggregate specific time
docker-compose exec aggregator python main.py manual "2025-09-05T10:00:00"

# Backfill date range
docker-compose exec aggregator python main.py backfill "2025-09-05T00:00:00" "2025-09-05T23:59:59"
```

### Database Migration

```bash
# Run migrations
docker-compose exec api alembic upgrade head

# Create new migration
docker-compose exec api alembic revision --autogenerate -m "description"
```

## API Endpoints

### Public (No Authentication)

- `GET /api/public/models` - List all models with latest status
- `GET /api/public/models/{id}/latest` - Model details with group status
- `GET /api/public/models/{id}/groups/{group_id}/series` - Time series data
- `GET /api/public/export.csv` - Export data as CSV

### Admin (Authentication Required)

- `POST /api/admin/login` - Admin login
- `GET /api/admin/config` - Get all configuration
- `POST/PATCH/DELETE /api/admin/models` - Model management
- `POST/PATCH/DELETE /api/admin/groups` - Group management
- `POST/PATCH/DELETE /api/admin/thresholds` - Threshold management
- `POST /api/admin/datasources` - Data source management

## Monitoring

### Health Checks

- **API**: http://localhost:8000/healthz
- **System**: Check Docker container status

### Logs

```bash
# View aggregator logs
docker-compose logs -f aggregator

# View API logs
docker-compose logs -f api
```

## Development

### Backend Development

```bash
cd backend
pip install -r ../requirements.txt
export PYTHONPATH=.
uvicorn app.main:app --reload
```

### Frontend Development

```bash
cd frontend
npm install
npm run dev
```

### Database Setup

```bash
# Create migration
alembic revision --autogenerate -m "initial"

# Run migrations
alembic upgrade head
```

## Production Deployment

### 1. Security Configuration

- Change default admin password
- Use strong JWT secret keys
- Configure HTTPS with SSL certificates
- Restrict database access

### 2. Monitoring

- Set up container monitoring
- Configure log aggregation
- Set up alerting for service failures

### 3. Backup

- Regular database backups
- Configuration backup
- Log retention policies

## Troubleshooting

### Common Issues

1. **Aggregator not running**: Check remote database connectivity
2. **No data showing**: Verify model/group mappings and data source configuration
3. **Authentication errors**: Check JWT configuration and admin user setup
4. **Time zone issues**: Ensure consistent UTC usage across services

### Debug Commands

```bash
# Test remote database connection
docker-compose exec aggregator python -c "from src.remote_fetcher import RemoteFetcher; print(RemoteFetcher().test_connection())"

# Check local database
docker-compose exec db mysql -u statususer -p statusdb

# View container logs
docker-compose logs <service-name>
```

## License

This project is licensed under the MIT License - see the LICENSE file for details.
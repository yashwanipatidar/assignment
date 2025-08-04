# 🐳 Docker Setup

## Quick Docker Start

### Option 1: Using Docker Compose (Recommended)
```bash
# Build and run
docker-compose up --build

# Access at: http://localhost:5000
```

### Option 2: Using Docker directly
```bash
# Build image
docker build -t court-fetcher .

# Run container
docker run -p 5000:5000 court-fetcher

# Access at: http://localhost:5000
```

## Commands

```bash
# Stop containers
docker-compose down

# View logs
docker-compose logs -f

# Rebuild
docker-compose up --build

# Clean up
docker-compose down -v
```

## For GitHub Reviewers

This project includes Docker support for easy testing:

1. **Clone the repository**
2. **Run**: `docker-compose up --build`
3. **Access**: `http://localhost:5000`

No local Python setup required!

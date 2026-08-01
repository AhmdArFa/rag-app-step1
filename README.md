# RAG App Step 1

A simple retrieval-augmented generation (RAG) application starter built with Python and Docker.

## Features
- FastAPI backend service
- Dockerized development setup
- Health check endpoint
- Modular app structure for future RAG enhancements

## Project Structure
- `backend/` - FastAPI application code
- `docker-compose.yml` - Docker Compose configuration

## Running Locally
```bash
docker compose up --build
```

Then open:
- http://localhost:8000/health

## Development
```bash
cd backend
pip install -r requirements.txt
```

## License
This project is for educational and development purposes.

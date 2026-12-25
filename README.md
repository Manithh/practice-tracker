# Coding Practice Tracker
FastAPI + SQLAlchemy + PostgreSQL API to track Python/SQL interview practice.

## Run locally (needs Docker)
    docker compose up --build
Open http://localhost:8000/docs, create a user with POST /users, then click Authorize.

## Run tests
    pip install -r requirements.txt
    python -m pytest
Tests use a local SQLite file. They wipe the database in DATABASE_URL, so never point it at real data.

## Deploy free
1. Push this folder to a public GitHub repository.
2. Create a Neon project and copy its connection string.
3. In Render, choose New > Blueprint and select the repository.
4. Paste the Neon string as DATABASE_URL. Pick regions close to each other.
5. Open <your-render-url>/docs

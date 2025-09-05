from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import os
from dotenv import load_dotenv

from .models.base import engine, Base, get_db, SessionLocal
from .models.models import AdminUser
from .core.auth import get_password_hash
from .api.public import router as public_router
from .api.admin import router as admin_router

load_dotenv()

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    # Create tables
    Base.metadata.create_all(bind=engine)
    
    # Create default admin user if not exists
    db = SessionLocal()
    try:
        default_username = os.getenv("DEFAULT_ADMIN_USERNAME", "admin")
        default_password = os.getenv("DEFAULT_ADMIN_PASSWORD", "admin123")
        
        existing_admin = db.query(AdminUser).filter(AdminUser.username == default_username).first()
        if not existing_admin:
            admin_user = AdminUser(
                username=default_username,
                password_hash=get_password_hash(default_password),
                role="admin"
            )
            db.add(admin_user)
            db.commit()
            print(f"Created default admin user: {default_username}/{default_password}")
    finally:
        db.close()
    
    yield
    # Shutdown

app = FastAPI(
    title="API Status Dashboard",
    description="Monitor and track API model performance metrics",
    version="1.0.0",
    lifespan=lifespan
)

# CORS configuration
origins = os.getenv("CORS_ORIGINS", '["http://localhost:3000"]')
if isinstance(origins, str):
    import json
    origins = json.loads(origins)

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(public_router)
app.include_router(admin_router)

@app.get("/")
async def root():
    return {"message": "API Status Dashboard is running"}

@app.get("/healthz")
async def health_check():
    return {"status": "healthy"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware

from app.database import engine, SessionLocal, Base
from app.config import settings
from app.core.security import hash_password
from app.models import user, vehicle, booking  # noqa: F401 — imports needed for table creation
from app.routers import auth, admin, client, driver




def seed_admin():
    
    from app.models.user import User, UserRole

    db = SessionLocal()
    try:
        existing = db.query(User).filter(User.email == settings.ADMIN_EMAIL).first()
        if not existing:
            admin_user = User(
                name=settings.ADMIN_NAME,
                email=settings.ADMIN_EMAIL,
                phone=settings.ADMIN_PHONE,
                password=hash_password(settings.ADMIN_PASSWORD),
                role=UserRole.admin,
            )
            db.add(admin_user)
            db.commit()
            print(f" Admin account created: {settings.ADMIN_EMAIL}")
        else:
            print(f"  Admin already exists: {settings.ADMIN_EMAIL}")
    finally:
        db.close()


# --------------------------------------------------------------------------- #
#  Lifespan (runs on startup and shutdown)                                     #
# --------------------------------------------------------------------------- #

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    print("🚀  Starting PTS Car Rental API...")
    Base.metadata.create_all(bind=engine)   # create tables if not exist
    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
    seed_admin()
    yield
    # Shutdown (nothing to clean up for now)
    print("👋  PTS Car Rental API stopped.")




app = FastAPI(
    title="PTS Car Rental API",

    version="1.0.0",
    lifespan=lifespan,
)



app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],          # In production: list specific frontend URLs
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)



os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=settings.UPLOAD_DIR), name="uploads")



app.include_router(auth.router)
app.include_router(admin.router)
app.include_router(client.router)
app.include_router(driver.router)



@app.get("/", tags=["Root"])
def root():
    return {
        "message": "Welcome to the PTS Car Rental API",
        "docs": "/docs",
        "redoc": "/redoc",
    }
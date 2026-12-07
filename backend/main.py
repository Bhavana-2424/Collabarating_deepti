from routes import risk, routing, tracking

from fastapi.middleware.cors import CORSMiddleware
from models.review import Review
from routes.reviews import router as reviews_router

from models.booking import Booking
from routes.bookings import router as bookings_router

from models.provider import Provider
from routes.providers import router as providers_router

from routes.auth import router as auth_router
from fastapi import FastAPI
from routes.services import router as services_router

from database.connection import Base, engine
from database.local_upgrade import upgrade_local_db
from models.user import User

app = FastAPI(
    title="Women Safety Platform",
    description="Women-for-Women Services and Safety Route Recommendations",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://127.0.0.1:5500",
        "http://localhost:5500"
    ],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"]
)

# Create database tables
Base.metadata.create_all(bind=engine)
upgrade_local_db(engine)

app.include_router(services_router)
app.include_router(auth_router)
app.include_router(providers_router)
app.include_router(bookings_router)
app.include_router(reviews_router)
app.include_router(risk.router)
app.include_router(routing.router)
app.include_router(tracking.router)

@app.get("/")
def home():
    return {
        "message": "Welcome to Women Safety Platform",
        "status": "Backend is running successfully"
    }

@app.get("/health")
def health_check():
    return {"status": "healthy"}

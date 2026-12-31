import logging

logging.basicConfig(level=logging.INFO)

from app.routes.chat import router as chat_router
from fastapi import FastAPI

app = FastAPI(
    title="BidScope API",
    description="REST API for BidScope",
    version="1.0.0"
)
app.include_router(chat_router)

@app.get("/")
def home():
    return {
        "message": "Welcome to BidScope API!"
    }


@app.get("/health")
def health_check():
    return {
        "status": "running"
    }
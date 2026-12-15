from fastapi import FastAPI

from backend.app.api.application import router as application_router
from backend.app.api.chat import router as chat_router

app = FastAPI(
    title="Enterprise AI Chatbot API",
    description="Backend API for the Enterprise Application-Aware AI Chatbot",
    version="1.0.0"
)

app.include_router(application_router)
app.include_router(chat_router)

@app.get("/")
def root():
    return {
        "message": "Enterprise AI Chatbot API is running"
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy"
    }

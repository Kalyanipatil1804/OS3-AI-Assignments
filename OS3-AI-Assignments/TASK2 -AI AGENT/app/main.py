"""
main.py
--------
FastAPI application entry point.

Endpoints:
    GET  /health -> service health check
    POST /chat   -> main agent chat endpoint

Run with:
    uvicorn app.main:app --reload
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from app.models import ChatRequest, ChatResponse, HealthResponse
from app.agent import agent
from app.logger import get_logger

logger = get_logger(__name__)

app = FastAPI(
    title="AI Agent with Tool Calling",
    description="An intelligent AI agent that selects and invokes tools based on user intent.",
    version="1.0.0",
)

# Allow all origins for local development / Streamlit UI access.
# Restrict this in a real production deployment.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health", response_model=HealthResponse, tags=["System"])
async def health() -> HealthResponse:
    """Simple health check endpoint."""
    return HealthResponse(status="running")


@app.post("/chat", response_model=ChatResponse, tags=["Agent"])
async def chat(request: ChatRequest) -> ChatResponse:
    """
    Main chat endpoint.

    Accepts a user query, routes it through the AI Agent, which selects
    and executes the correct tool, and returns a natural language response.
    """
    query = request.query.strip()

    if not query:
        raise HTTPException(status_code=400, detail="Query cannot be empty.")

    try:
        result = agent.run(query)
        return ChatResponse(
            success=True,
            tool=result["tool"],
            response=result["response"],
            raw_data=result.get("raw_data"),
        )
    except Exception as exc:
        logger.exception("Unhandled error in /chat: %s", exc)
        raise HTTPException(
            status_code=500, detail="Internal server error while processing your request."
        )


if __name__ == "__main__":
    import uvicorn
    from app.config import settings

    uvicorn.run("app.main:app", host=settings.HOST, port=settings.PORT, reload=True)

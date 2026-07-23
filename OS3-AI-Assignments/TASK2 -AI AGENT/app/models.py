"""
models.py
----------
Pydantic models used for request validation and response serialization
across the FastAPI endpoints.
"""

from typing import Optional, Any
from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    """Schema for the incoming /chat request body."""
    query: str = Field(..., min_length=1, description="The user's natural language query")


class ChatResponse(BaseModel):
    """Schema for the outgoing /chat response body."""
    success: bool = True
    tool: str = Field(..., description="Name of the tool that was selected/used")
    response: str = Field(..., description="Final natural language answer for the user")
    raw_data: Optional[Any] = Field(None, description="Optional raw tool output for debugging")


class ErrorResponse(BaseModel):
    """Schema used for graceful error responses."""
    success: bool = False
    message: str


class HealthResponse(BaseModel):
    """Schema for the /health endpoint."""
    status: str = "running"

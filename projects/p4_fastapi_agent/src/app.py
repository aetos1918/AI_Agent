"""
Project 4: FastAPI AI Agent Service
Reference implementation — CPU-only, no external API keys required for tests.
"""
from __future__ import annotations

import hashlib
import time
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from typing import AsyncIterator

from fastapi import FastAPI, Depends, HTTPException, Request
from fastapi.responses import StreamingResponse
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel


# ---------------------------------------------------------------------------
# Models
# ---------------------------------------------------------------------------

class QueryRequest(BaseModel):
    question: str
    max_steps: int = 5


class QueryResponse(BaseModel):
    question: str
    answer: str
    steps: int
    tool_calls: list[str] = []


class HealthResponse(BaseModel):
    status: str
    version: str = "1.0.0"


# ---------------------------------------------------------------------------
# In-memory Rate Limiter (sliding window)
# ---------------------------------------------------------------------------

@dataclass
class InMemoryRateLimiter:
    limit: int = 10
    window_seconds: int = 60
    _requests: dict = field(default_factory=dict)

    def is_allowed(self, key: str) -> bool:
        now = time.time()
        window_start = now - self.window_seconds
        if key not in self._requests:
            self._requests[key] = []
        # Remove old entries
        self._requests[key] = [t for t in self._requests[key] if t > window_start]
        if len(self._requests[key]) >= self.limit:
            return False
        self._requests[key].append(now)
        return True

    def reset(self, key: str) -> None:
        self._requests.pop(key, None)


# ---------------------------------------------------------------------------
# Auth
# ---------------------------------------------------------------------------

VALID_KEY_HASHES: set[str] = {
    # sha256("test-api-key-12345")
    hashlib.sha256(b"test-api-key-12345").hexdigest(),
    # sha256("admin-key-99999")
    hashlib.sha256(b"admin-key-99999").hexdigest(),
}

security = HTTPBearer(auto_error=False)


def verify_api_key(credentials: HTTPAuthorizationCredentials = Depends(security)) -> str:
    if credentials is None:
        raise HTTPException(status_code=401, detail="Missing API key")
    h = hashlib.sha256(credentials.credentials.encode()).hexdigest()
    if h not in VALID_KEY_HASHES:
        raise HTTPException(status_code=401, detail="Invalid API key")
    return credentials.credentials


# ---------------------------------------------------------------------------
# Mock Agent (CPU-only ReAct loop)
# ---------------------------------------------------------------------------

TOOLS = {
    "calculator": lambda expr: str(eval(expr, {"__builtins__": {}}, {})),
    "text_search": lambda query: f"Found: information about '{query}' in knowledge base.",
    "weather_mock": lambda city: f"Weather in {city}: 22°C, partly cloudy.",
}


async def run_agent(question: str, max_steps: int = 5) -> dict:
    """
    Simplified ReAct loop (mock, no LLM API needed).
    Demonstrates the pattern for testing.
    """
    steps = 0
    tool_calls = []
    answer = ""

    # Mock agent logic based on keywords
    q_lower = question.lower()
    if any(op in q_lower for op in ["+", "-", "*", "/", "calculate", "compute", "sum"]):
        # Extract expression
        import re
        expr_match = re.search(r'[\d\s\+\-\*\/\.]+', question)
        if expr_match:
            try:
                result = TOOLS["calculator"](expr_match.group().strip())
                tool_calls.append(f"calculator({expr_match.group().strip()})")
                answer = f"The result is: {result}"
                steps = 1
            except Exception:
                answer = "I could not evaluate that expression."
                steps = 1
    elif any(w in q_lower for w in ["weather", "temperature", "forecast"]):
        city_match = question.split()[-1] if question.split() else "Unknown"
        result = TOOLS["weather_mock"](city_match)
        tool_calls.append(f"weather_mock({city_match})")
        answer = result
        steps = 1
    elif any(w in q_lower for w in ["search", "find", "what is", "explain"]):
        result = TOOLS["text_search"](question)
        tool_calls.append(f"text_search({question[:30]}...)")
        answer = result
        steps = 1
    else:
        answer = f"I understood your question: '{question}'. Based on available tools, I can help with calculations, weather, and information search."
        steps = 1

    return {"answer": answer, "steps": steps, "tool_calls": tool_calls}


# ---------------------------------------------------------------------------
# App State
# ---------------------------------------------------------------------------

class AppState:
    rate_limiter: InMemoryRateLimiter = InMemoryRateLimiter()


app_state = AppState()


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    app.state.rate_limiter = InMemoryRateLimiter(limit=10, window_seconds=60)
    yield
    # Shutdown (nothing to close in this mock)


# ---------------------------------------------------------------------------
# FastAPI App
# ---------------------------------------------------------------------------

def create_app() -> FastAPI:
    app = FastAPI(
        title="AI Agent Service",
        description="Project 4: FastAPI AI Agent with tool calling",
        version="1.0.0",
        lifespan=lifespan,
    )

    @app.get("/health", response_model=HealthResponse)
    async def health():
        return HealthResponse(status="ok")

    @app.post("/query", response_model=QueryResponse)
    async def query(
        request: Request,
        body: QueryRequest,
        api_key: str = Depends(verify_api_key),
    ):
        # Rate limit by API key
        rl = getattr(request.app.state, "rate_limiter", app_state.rate_limiter)
        if not rl.is_allowed(api_key):
            raise HTTPException(
                status_code=429,
                detail="Rate limit exceeded",
                headers={"Retry-After": "60"},
            )

        result = await run_agent(body.question, body.max_steps)
        return QueryResponse(
            question=body.question,
            answer=result["answer"],
            steps=result["steps"],
            tool_calls=result["tool_calls"],
        )

    @app.post("/stream")
    async def stream(
        request: Request,
        body: QueryRequest,
        api_key: str = Depends(verify_api_key),
    ):
        """Stream agent response as Server-Sent Events."""
        result = await run_agent(body.question, body.max_steps)
        words = result["answer"].split()

        async def event_generator() -> AsyncIterator[str]:
            import json
            for word in words:
                yield f"data: {json.dumps({'token': word + ' '})}\n\n"
            yield "data: [DONE]\n\n"

        return StreamingResponse(
            event_generator(),
            media_type="text/event-stream",
            headers={"X-Accel-Buffering": "no"},
        )

    @app.get("/tools")
    async def list_tools(api_key: str = Depends(verify_api_key)):
        return {"tools": list(TOOLS.keys())}

    return app


app = create_app()

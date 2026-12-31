# Project 4: FastAPI AI Agent Service

**AI Engineering Masterclass — Vol 4–5 Capstone**

## Overview
Build a production-ready FastAPI service that exposes a tool-calling AI agent as a REST API with streaming support, authentication, rate limiting, and proper error handling.

## Learning Objectives
- Build a FastAPI app with lifespan context manager and dependency injection
- Implement JWT/API-key authentication middleware
- Add Redis-based sliding-window rate limiting
- Implement Server-Sent Events (SSE) streaming for LLM responses
- Build a ReAct agent loop with tool calling
- Write integration tests with httpx TestClient

## Project Structure
```
p4_fastapi_agent/
├── src/
│   ├── app.py              # FastAPI application factory
│   ├── agent.py            # ReAct agent loop with tools
│   ├── auth.py             # API key authentication
│   ├── rate_limiter.py     # Token bucket rate limiter
│   └── models.py           # Pydantic request/response models
├── tests/
│   ├── test_app.py         # Integration tests for HTTP endpoints
│   ├── test_agent.py       # Unit tests for agent loop
│   └── test_rate_limiter.py
├── pyproject.toml
└── README.md
```

## Lab Exercises

### Lab 4.1: FastAPI Application Structure
Implement the FastAPI app with lifespan, dependency injection, and proper error handlers. Test that all endpoints return correct status codes.

### Lab 4.2: Authentication Middleware
Implement API key authentication using `HTTPBearer`. Add hashed key validation (never store plaintext keys). Test with valid/invalid keys.

### Lab 4.3: Rate Limiting
Implement in-memory sliding window rate limiter (no Redis required for CPU-only). Test that 429 is returned after limit exceeded.

### Lab 4.4: Agent Tool Loop
Implement a ReAct agent with 3 tools: calculator, text_search, and weather_mock. Test that the agent correctly selects tools and formats output.

### Lab 4.5: SSE Streaming
Implement the `/stream` endpoint that yields tokens as server-sent events. Test that the client receives all tokens in order.

## Assessment Criteria
- [ ] All endpoints tested with httpx AsyncClient
- [ ] Authentication returns 401 for invalid keys
- [ ] Rate limiter returns 429 after N requests
- [ ] Agent loop terminates correctly (no infinite loops)
- [ ] Streaming endpoint yields properly formatted SSE

"""
Security middleware for request processing.

Provides:
- Request ID injection for tracing
- Structured logging with secret redaction
- Request size limiting
- Security headers
"""

import logging
import re
import time
import uuid
from collections.abc import Callable
from typing import Any

import structlog
from fastapi import FastAPI, Request, Response
from starlette.middleware.base import BaseHTTPMiddleware

from app.config import get_settings

# Mapping of string log levels to logging constants
LOG_LEVELS = {
    "DEBUG": logging.DEBUG,
    "INFO": logging.INFO,
    "WARNING": logging.WARNING,
    "ERROR": logging.ERROR,
    "CRITICAL": logging.CRITICAL,
}


def configure_logging():
    """Configure structlog for structured JSON logging."""
    settings = get_settings()
    log_level = LOG_LEVELS.get(settings.log_level.upper(), logging.INFO)
    
    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.processors.add_log_level,
            structlog.processors.TimeStamper(fmt="iso"),
            redact_secrets_processor,
            structlog.processors.JSONRenderer(),
        ],
        wrapper_class=structlog.make_filtering_bound_logger(log_level),
        context_class=dict,
        logger_factory=structlog.PrintLoggerFactory(),
        cache_logger_on_first_use=True,
    )


def redact_secrets_processor(
    logger: Any,
    method_name: str,
    event_dict: dict[str, Any],
) -> dict[str, Any]:
    """
    Processor to redact sensitive information from logs.
    
    Redacts:
    - Bearer tokens
    - Password fields
    - API keys
    - JWT tokens
    """
    # Patterns to redact
    patterns = [
        (r"Bearer\s+[A-Za-z0-9\-_]+\.[A-Za-z0-9\-_]+\.[A-Za-z0-9\-_]+", "Bearer [REDACTED]"),
        (r"Bearer\s+[A-Za-z0-9\-_]{20,}", "Bearer [REDACTED]"),
        (r'"password"\s*:\s*"[^"]*"', '"password": "[REDACTED]"'),
        (r'"token"\s*:\s*"[^"]*"', '"token": "[REDACTED]"'),
        (r'"api_key"\s*:\s*"[^"]*"', '"api_key": "[REDACTED]"'),
        (r'"secret"\s*:\s*"[^"]*"', '"secret": "[REDACTED]"'),
    ]
    
    def redact_value(value: Any) -> Any:
        if isinstance(value, str):
            for pattern, replacement in patterns:
                value = re.sub(pattern, replacement, value, flags=re.IGNORECASE)
        elif isinstance(value, dict):
            return {k: redact_value(v) for k, v in value.items()}
        elif isinstance(value, list):
            return [redact_value(v) for v in value]
        return value
    
    return {k: redact_value(v) for k, v in event_dict.items()}


class RequestIDMiddleware(BaseHTTPMiddleware):
    """Middleware to add request ID to each request."""
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        request_id = request.headers.get("X-Request-ID", str(uuid.uuid4()))
        
        # Store request ID in request state
        request.state.request_id = request_id
        
        # Log request start
        logger = structlog.get_logger()
        await logger.ainfo(
            "request_started",
            request_id=request_id,
            method=request.method,
            path=request.url.path,
            client_ip=request.client.host if request.client else None,
        )
        
        start_time = time.time()
        
        response = await call_next(request)
        
        # Calculate duration
        duration_ms = (time.time() - start_time) * 1000
        
        # Log request completion
        await logger.ainfo(
            "request_completed",
            request_id=request_id,
            method=request.method,
            path=request.url.path,
            status_code=response.status_code,
            duration_ms=round(duration_ms, 2),
        )
        
        # Add request ID to response headers
        response.headers["X-Request-ID"] = request_id
        
        return response


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Middleware to add security headers to responses."""
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        response = await call_next(request)
        
        # Add security headers
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        
        return response


class RequestSizeLimitMiddleware(BaseHTTPMiddleware):
    """Middleware to limit request body size."""
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        settings = get_settings()
        max_size = settings.max_request_size_bytes
        
        content_length = request.headers.get("content-length")
        if content_length:
            if int(content_length) > max_size:
                return Response(
                    content=f"Request body too large. Maximum size: {max_size} bytes",
                    status_code=413,
                    media_type="text/plain",
                )
        
        return await call_next(request)


def setup_middleware(app: FastAPI) -> None:
    """Set up all security middleware for the application."""
    configure_logging()
    
    # Add middleware in reverse order (last added = first executed)
    app.add_middleware(SecurityHeadersMiddleware)
    app.add_middleware(RequestIDMiddleware)
    app.add_middleware(RequestSizeLimitMiddleware)

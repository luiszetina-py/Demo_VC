"""Multi-tenant isolation, sliding-window rate limiting, and security headers middleware."""

from __future__ import annotations

import time
from collections import defaultdict, deque
from typing import Callable

from fastapi import Request, Response
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware


class SecurityAndRateLimitMiddleware(BaseHTTPMiddleware):
    """Enforces multi-tenant context, rate limits, and strict response security headers."""

    def __init__(self, app, max_requests_per_minute: int = 240):
        super().__init__(app)
        self.max_requests_per_minute = max_requests_per_minute
        self._buckets: dict[str, deque[float]] = defaultdict(deque)

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        tenant_id = request.headers.get("X-Tenant-ID", "paymex-demo-tenant").strip()
        if not tenant_id or len(tenant_id) > 64:
            tenant_id = "paymex-demo-tenant"
        request.state.tenant_id = tenant_id

        client_ip = request.client.host if request.client else "127.0.0.1"
        bucket_key = f"{tenant_id}:{client_ip}"
        now = time.monotonic()
        q = self._buckets[bucket_key]
        while q and now - q[0] > 60.0:
            q.popleft()
        if len(q) >= self.max_requests_per_minute:
            return JSONResponse(
                status_code=429,
                content={
                    "error": "rate_limit_exceeded",
                    "detail": "Límite de peticiones alcanzado. Reintenta en unos segundos.",
                },
            )
        q.append(now)

        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["X-Tenant-Scope"] = tenant_id
        return response

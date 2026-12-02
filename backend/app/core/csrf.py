"""Cross-site request protection for cookie-authenticated, state-changing requests.

The session cookie is SameSite=Lax, which already stops most cross-site POSTs. As defence in
depth (e.g. a compromised sibling subdomain counts as "same-site"), unsafe requests whose
Origin is neither this host nor an allowed CORS origin are rejected.
"""

from urllib.parse import urlsplit

from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import JSONResponse, Response

SAFE_METHODS = frozenset({"GET", "HEAD", "OPTIONS"})


class OriginCheckMiddleware(BaseHTTPMiddleware):
    def __init__(self, app: object, allowed_origins: list[str]) -> None:
        super().__init__(app)  # type: ignore[arg-type]
        self._allowed = {o.rstrip("/") for o in allowed_origins}

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        if request.method not in SAFE_METHODS:
            origin = request.headers.get("origin")
            if origin is not None and not self._is_allowed(origin, request):
                return JSONResponse({"detail": "Origem do pedido não permitida"}, status_code=403)
        return await call_next(request)

    def _is_allowed(self, origin: str, request: Request) -> bool:
        if origin.rstrip("/") in self._allowed:
            return True
        host = request.headers.get("host")
        return host is not None and urlsplit(origin).netloc == host

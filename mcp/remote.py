"""Public read-only HTTP transport. No secrets or write tools."""
import os
import time

import uvicorn
from starlette.responses import JSONResponse
from server import app

@app.custom_route("/health", methods=["GET"])
async def health(request):
    return JSONResponse({"status": "ok", "service": "Sahien", "mode": "read-only"})

inner = app.streamable_http_app()
MAX_BODY = 65536
# Small per-process global token bucket; no user identifiers stored.
tokens = 30.0
last = time.monotonic()

async def limited(scope, receive, send):
    global tokens, last
    if scope["type"] != "http" or scope["path"] != "/mcp":
        return await inner(scope, receive, send)
    now = time.monotonic()
    tokens = min(30.0, tokens + (now - last) * 2.0)
    last = now
    if tokens < 1:
        return await JSONResponse({"error": "Rate limit; retry later"}, status_code=429,
                                  headers={"Retry-After": "1"})(scope, receive, send)
    tokens -= 1
    if scope["method"] == "POST":
        # Bound even chunked requests before handing them to the SDK.
        body = bytearray()
        while True:
            message = await receive()
            if message["type"] == "http.disconnect":
                return
            if len(body) + len(message.get("body", b"")) > MAX_BODY:
                return await JSONResponse({"error": "Request too large"}, status_code=413)(scope, receive, send)
            body.extend(message.get("body", b""))
            if not message.get("more_body", False):
                break
        delivered = False
        async def replay():
            nonlocal delivered
            if delivered:
                return await receive()
            delivered = True
            return {"type": "http.request", "body": bytes(body), "more_body": False}
        return await inner(scope, replay, send)
    return await inner(scope, receive, send)

if __name__ == "__main__":
    uvicorn.run(limited, host="0.0.0.0", port=int(os.getenv("PORT", "8000")),
                limit_concurrency=30, timeout_keep_alive=5, access_log=False)

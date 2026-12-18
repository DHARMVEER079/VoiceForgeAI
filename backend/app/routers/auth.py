import os
import hmac
import json
import time
import base64
import hashlib
import secrets
from typing import Optional, Dict, Any
from fastapi import APIRouter, HTTPException, Request, Response
from pydantic import BaseModel

router = APIRouter(prefix="/api", tags=["auth"])

# Stateless secret for HMAC-SHA256 tokens (survives Render free-tier container restarts)
AUTH_SECRET = os.environ.get("AUTH_SECRET") or os.environ.get("VOICEFORGE_AUTH_SECRET") or "voiceforge-local-dev-secret-change-in-prod"
COOKIE_NAME = "vf_session"
TOKEN_TTL_SECONDS = 60 * 60 * 24 * 7  # 7 days

# In-memory user registry (pre-seeded on every boot from env vars so Render keep-alive always works)
_USERS: Dict[str, Dict[str, Any]] = {}


def _hash_password(password: str, salt_hex: Optional[str] = None) -> str:
    salt = bytes.fromhex(salt_hex) if salt_hex else secrets.token_bytes(16)
    derived = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=16384, r=8, p=1, dklen=32)
    return f"{salt.hex()}:{derived.hex()}"


def _verify_password(password: str, stored_hash: str) -> bool:
    try:
        salt_hex, expected_hex = stored_hash.split(":", 1)
        computed = _hash_password(password, salt_hex=salt_hex).split(":", 1)[1]
        return hmac.compare_digest(computed, expected_hex)
    except Exception:
        return False


def _sign_token(payload: Dict[str, Any]) -> str:
    data = base64.urlsafe_b64encode(json.dumps(payload, separators=(",", ":")).encode("utf-8")).decode("ascii").rstrip("=")
    sig = hmac.new(AUTH_SECRET.encode("utf-8"), data.encode("utf-8"), hashlib.sha256).digest()
    sig_b64 = base64.urlsafe_b64encode(sig).decode("ascii").rstrip("=")
    return f"{data}.{sig_b64}"


def _verify_token(token: str) -> Optional[Dict[str, Any]]:
    try:
        if not token or "." not in token:
            return None
        data_b64, sig_b64 = token.split(".", 1)
        expected_sig = hmac.new(AUTH_SECRET.encode("utf-8"), data_b64.encode("utf-8"), hashlib.sha256).digest()
        expected_b64 = base64.urlsafe_b64encode(expected_sig).decode("ascii").rstrip("=")
        if not hmac.compare_digest(sig_b64, expected_b64):
            return None
        pad = "=" * (-len(data_b64) % 4)
        payload = json.loads(base64.urlsafe_b64decode(data_b64 + pad).decode("utf-8"))
        if payload.get("exp", 0) < time.time():
            return None
        return payload
    except Exception:
        return None


def _seed_keepalive_user():
    email = (os.environ.get("KEEPALIVE_EMAIL") or "demo@voiceforge.ai").strip().lower()
    password = os.environ.get("KEEPALIVE_PASSWORD") or "voiceforge123"
    if email and password:
        _USERS[email] = {
            "id": "usr_keepalive",
            "email": email,
            "name": "VoiceForge Studio",
            "passwordHash": _hash_password(password),
            "createdAt": time.time(),
        }


_seed_keepalive_user()


class RegisterRequest(BaseModel):
    email: str
    password: str
    name: Optional[str] = None


class LoginRequest(BaseModel):
    email: str
    password: str


def _extract_token(request: Request) -> Optional[str]:
    auth_header = request.headers.get("Authorization") or ""
    if auth_header.lower().startswith("bearer "):
        return auth_header[7:].strip()
    return request.cookies.get(COOKIE_NAME)


def _set_session_cookie(response: Response, token: str):
    is_prod = bool(os.environ.get("RENDER") or os.environ.get("NODE_ENV") == "production")
    response.set_cookie(
        key=COOKIE_NAME,
        value=token,
        httponly=True,
        samesite="lax",
        secure=is_prod,
        max_age=TOKEN_TTL_SECONDS,
        path="/",
    )


@router.get("/health")
async def api_health():
    """Lightweight health check endpoint for Render Free Tier keep-alive pings."""
    return {
        "status": "healthy",
        "service": "VoiceForge AI",
        "seededKeepAlive": bool(os.environ.get("KEEPALIVE_EMAIL") or "demo@voiceforge.ai" in _USERS),
        "timestamp": time.time(),
    }


@router.post("/auth/register")
async def register(req: RegisterRequest, response: Response):
    email = req.email.strip().lower()
    if "@" not in email or len(req.password) < 6:
        raise HTTPException(status_code=400, detail="Valid email and password (6+ chars) are required.")
    if email in _USERS:
        raise HTTPException(status_code=409, detail="An account with this email already exists.")

    user_id = f"usr_{secrets.token_hex(6)}"
    display_name = (req.name or email.split("@")[0]).strip()
    _USERS[email] = {
        "id": user_id,
        "email": email,
        "name": display_name,
        "passwordHash": _hash_password(req.password),
        "createdAt": time.time(),
    }

    payload = {
        "sub": user_id,
        "email": email,
        "name": display_name,
        "exp": int(time.time() + TOKEN_TTL_SECONDS),
    }
    token = _sign_token(payload)
    _set_session_cookie(response, token)
    return {"success": True, "token": token, "user": {"id": user_id, "email": email, "name": display_name}}


@router.post("/auth/login")
async def login(req: LoginRequest, response: Response):
    email = req.email.strip().lower()
    user = _USERS.get(email)
    if not user or not _verify_password(req.password, user["passwordHash"]):
        raise HTTPException(status_code=401, detail="Invalid email or password.")

    payload = {
        "sub": user["id"],
        "email": user["email"],
        "name": user["name"],
        "exp": int(time.time() + TOKEN_TTL_SECONDS),
    }
    token = _sign_token(payload)
    _set_session_cookie(response, token)
    return {
        "success": True,
        "token": token,
        "user": {"id": user["id"], "email": user["email"], "name": user["name"]},
    }


@router.post("/auth/logout")
async def logout(response: Response):
    response.delete_cookie(key=COOKIE_NAME, path="/")
    return {"success": True, "message": "Signed out."}


@router.get("/auth/me")
async def auth_me(request: Request):
    token = _extract_token(request)
    payload = _verify_token(token) if token else None
    if not payload:
        raise HTTPException(status_code=401, detail="Not authenticated.")
    return {
        "success": True,
        "user": {
            "id": payload.get("sub"),
            "email": payload.get("email"),
            "name": payload.get("name"),
        },
    }

from __future__ import annotations

from datetime import datetime, timedelta, timezone

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from fastapi import Depends, Header, HTTPException, status
from sqlalchemy.orm import Session

from .config import settings
from .database import get_db
from .models import Membership, User, Workspace

_hasher = PasswordHasher()


def hash_password(password: str) -> str:
    return _hasher.hash(password)


def verify_password(password: str, hashed: str) -> bool:
    try:
        return _hasher.verify(hashed, password)
    except VerifyMismatchError:
        return False


def create_access_token(user_id: str, workspace_id: str, role: str) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": user_id,
        "workspace_id": workspace_id,
        "role": role,
        "iat": now,
        "exp": now + timedelta(minutes=settings.access_token_minutes),
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def current_context(
    authorization: str | None = Header(default=None),
    x_workspace_id: str | None = Header(default=None),
    db: Session = Depends(get_db),
) -> dict:
    if (settings.local_demo and authorization is None) or (authorization == "Bearer demo-token" and settings.demo_mode):
        demo = db.query(Workspace).filter(Workspace.is_demo.is_(True)).first()
        user = db.query(User).filter(User.email == "demo@revenueos.local").first()
        if not demo or not user:
            raise HTTPException(status_code=503, detail="Demo workspace is not initialized")
        return {"user": user, "workspace": demo, "role": "Owner", "is_demo": True}

    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required")
    token = authorization.removeprefix("Bearer ").strip()
    try:
        payload = jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
    except jwt.PyJWTError as exc:
        raise HTTPException(status_code=401, detail="Invalid or expired session") from exc

    user = db.get(User, payload.get("sub"))
    if not user or not user.is_active:
        raise HTTPException(status_code=401, detail="User is unavailable")
    requested_workspace = x_workspace_id or payload.get("workspace_id")
    membership = db.query(Membership).filter(
        Membership.user_id == user.id,
        Membership.workspace_id == requested_workspace,
    ).first()
    workspace = db.get(Workspace, requested_workspace) if membership else None
    if not workspace:
        raise HTTPException(status_code=403, detail="Workspace access denied")
    return {"user": user, "workspace": workspace, "role": membership.role, "is_demo": workspace.is_demo}


def require_roles(*roles: str):
    def dependency(ctx: dict = Depends(current_context)):
        if ctx["role"] not in roles:
            raise HTTPException(status_code=403, detail="Insufficient workspace permissions")
        return ctx
    return dependency

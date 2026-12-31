from fastapi import APIRouter, Depends, HTTPException, Request, Response
from sqlalchemy import func
from sqlalchemy.orm import Session

from app import limits
from app.api import schemas as s
from app.config import settings
from app.database import get_db
from app.deps import COOKIE_NAME, get_current_user_optional
from app.models import User
from app.security import create_access_token, hash_password, verify_password

router = APIRouter(prefix="/auth", tags=["accounts"])
# Checked when the email is unknown, so both kinds of failure take equally long and the
# answer time doesn't give away who has an account.
_NOBODY = hash_password("no such account")


def _me(user: User) -> s.Me:
    return s.Me(id=user.id, email=user.email, full_name=user.full_name)


def _log_in(request: Request, response: Response, user: User) -> s.Me:
    response.set_cookie(
        COOKIE_NAME, create_access_token(user.id), max_age=settings.access_token_expire_minutes * 60,
        httponly=True, samesite="lax", secure=request.url.scheme == "https",
    )
    return _me(user)


def _by_email(db: Session, email: str) -> User | None:
    return db.query(User).filter(func.lower(User.email) == email.lower()).first()


@router.post("/signup", status_code=201)
def signup(body: s.Signup, request: Request, response: Response, db: Session = Depends(get_db)) -> s.Me:
    limits.SIGNUPS.hit(limits.address(request))
    if _by_email(db, body.email):
        raise HTTPException(409, "An account with that email already exists. Log in instead?")
    user = User(email=body.email.lower(), hashed_password=hash_password(body.password), full_name=body.full_name or None)
    db.add(user)
    db.commit()
    return _log_in(request, response, user)


@router.post("/login")
def login(body: s.Login, request: Request, response: Response, db: Session = Depends(get_db)) -> s.Me:
    # Per account and address, so nobody can lock someone else out from elsewhere.
    here = limits.address(request)
    key = f"{here} {body.email.lower()}"
    limits.FAILED_LOGINS.check(key)
    limits.FAILED_LOGINS_HERE.check(here)
    user = _by_email(db, body.email)
    if not verify_password(body.password, user.hashed_password if user else _NOBODY) or not user:
        limits.FAILED_LOGINS.count(key)
        limits.FAILED_LOGINS_HERE.count(here)
        raise HTTPException(400, "That email and password don't match.")
    limits.FAILED_LOGINS.forget(key)
    return _log_in(request, response, user)


@router.post("/logout")
def logout(response: Response) -> s.Ok:
    response.delete_cookie(COOKIE_NAME)
    return s.Ok()


@router.get("/me")
def me(user: User | None = Depends(get_current_user_optional)) -> s.Me | None:
    """Who is logged in, or null. Not an error, because the home page is for everyone."""
    return _me(user) if user else None

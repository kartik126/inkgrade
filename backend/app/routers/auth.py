# Auth endpoints — register, login, me, logout.
from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.dependencies import get_current_user
from app.models.user import User
from app.rate_limit import limiter
from app.schemas.auth import LoginRequest, RegisterRequest, TokenResponse, UserResponse
from app.schemas.student_portal import (
    StudentInfo,
    StudentLoginRequest,
    StudentTokenResponse,
)
from app.services.auth import (
    authenticate_user,
    create_access_token,
    create_student_access_token,
    create_user,
)
from app.services.student_portal import authenticate_student

router = APIRouter(prefix="/api/auth", tags=["auth"])

_COOKIE_NAME = "access_token"
_STUDENT_COOKIE_NAME = "student_access_token"
_COOKIE_OPTS = dict(httponly=True, samesite="lax", secure=False, path="/")


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
@limiter.limit("5/minute")
async def register(request: Request, body: RegisterRequest, db: AsyncSession = Depends(get_db)) -> User:
    """Create a new teacher account."""
    try:
        user = await create_user(db, email=body.email, password=body.password, full_name=body.full_name)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e))
    return user


@router.post("/login", response_model=TokenResponse)
@limiter.limit("10/minute")
async def login(request: Request, body: LoginRequest, response: Response, db: AsyncSession = Depends(get_db)) -> dict:
    """Authenticate and return a JWT. Also sets an httpOnly cookie."""
    user = await authenticate_user(db, email=body.email, password=body.password)
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")

    token = create_access_token(user.id)
    response.set_cookie(_COOKIE_NAME, token, **_COOKIE_OPTS)
    return {"access_token": token, "token_type": "bearer", "user": user}


@router.get("/me", response_model=UserResponse)
async def me(current_user: User = Depends(get_current_user)) -> User:
    """Return the currently authenticated user."""
    return current_user


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(response: Response) -> None:
    """Clear the auth cookie."""
    response.delete_cookie(_COOKIE_NAME, path="/")


@router.post("/student-login", response_model=StudentTokenResponse)
@limiter.limit("10/minute")
async def student_login(
    request: Request,
    body: StudentLoginRequest,
    response: Response,
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Authenticate a student via roll_number + class_code.

    Sets a separate `student_access_token` cookie so the same browser can also
    hold a teacher session without conflict.
    """
    student = await authenticate_student(
        db, roll_number=body.roll_number.strip(), class_code=body.class_code.strip().upper()
    )
    if not student:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid roll number or class code",
        )

    token = create_student_access_token(student.id)
    response.set_cookie(_STUDENT_COOKIE_NAME, token, **_COOKIE_OPTS)
    return {
        "access_token": token,
        "token_type": "bearer",
        "student": StudentInfo.model_validate(student),
    }


@router.post("/student-logout", status_code=status.HTTP_204_NO_CONTENT)
async def student_logout(response: Response) -> None:
    """Clear the student auth cookie."""
    response.delete_cookie(_STUDENT_COOKIE_NAME, path="/")

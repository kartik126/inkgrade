# Teacher-facing class-code management — students log in with these codes.
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.dependencies import get_current_user
from app.models.user import User
from app.schemas.student_portal import ClassCodeResponse, ClassCodeUpsertRequest
from app.services.student_portal import (
    get_or_create_class_code,
    list_class_codes_for_teacher,
    regenerate_class_code,
)

router = APIRouter(prefix="/api/class-codes", tags=["class-codes"])


@router.get("", response_model=list[ClassCodeResponse])
async def list_codes(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """List all class codes owned by the current teacher."""
    return await list_class_codes_for_teacher(db, current_user.id)


@router.post("", response_model=ClassCodeResponse)
async def upsert_code(
    body: ClassCodeUpsertRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get-or-create a class code for the given (class_name, section)."""
    code = await get_or_create_class_code(
        db, current_user.id, body.class_name.strip(), body.section.strip()
    )
    await db.commit()
    return code


@router.post("/regenerate", response_model=ClassCodeResponse)
async def regenerate_code(
    body: ClassCodeUpsertRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Replace the existing class code with a new value (invalidates students)."""
    code = await regenerate_class_code(
        db, current_user.id, body.class_name.strip(), body.section.strip()
    )
    await db.commit()
    return code

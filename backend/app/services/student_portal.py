# Service layer for the student portal: class-code generation, student auth,
# submission lookups scoped to a single student.
import secrets
import string
import uuid
from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.student import Student
from app.models.student_portal import ClassCode

# Characters used for class codes — readable, no ambiguous 0/O/1/I.
_CODE_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
_CODE_LEN = 6


def _generate_code() -> str:
    return "".join(secrets.choice(_CODE_ALPHABET) for _ in range(_CODE_LEN))


async def get_or_create_class_code(
    db: AsyncSession, teacher_id: uuid.UUID, class_name: str, section: str
) -> ClassCode:
    """Return the existing ClassCode for this (teacher, class, section) or create one."""
    result = await db.execute(
        select(ClassCode).where(
            ClassCode.teacher_id == teacher_id,
            ClassCode.class_name == class_name,
            ClassCode.section == section,
        )
    )
    existing = result.scalar_one_or_none()
    if existing:
        return existing

    # Retry on the very rare collision against the unique `code` column.
    for _ in range(5):
        candidate = _generate_code()
        clash = await db.execute(select(ClassCode).where(ClassCode.code == candidate))
        if clash.scalar_one_or_none() is None:
            row = ClassCode(
                teacher_id=teacher_id,
                class_name=class_name,
                section=section,
                code=candidate,
            )
            db.add(row)
            await db.flush()
            await db.refresh(row)
            return row
    raise RuntimeError("Could not generate a unique class code after 5 attempts")


async def list_class_codes_for_teacher(db: AsyncSession, teacher_id: uuid.UUID) -> list[ClassCode]:
    result = await db.execute(
        select(ClassCode).where(ClassCode.teacher_id == teacher_id).order_by(ClassCode.class_name, ClassCode.section)
    )
    return list(result.scalars().all())


async def regenerate_class_code(
    db: AsyncSession, teacher_id: uuid.UUID, class_name: str, section: str
) -> ClassCode:
    """Replace the existing code with a fresh one (invalidates previous logins)."""
    result = await db.execute(
        select(ClassCode).where(
            ClassCode.teacher_id == teacher_id,
            ClassCode.class_name == class_name,
            ClassCode.section == section,
        )
    )
    existing = result.scalar_one_or_none()
    if existing is None:
        return await get_or_create_class_code(db, teacher_id, class_name, section)

    for _ in range(5):
        candidate = _generate_code()
        clash = await db.execute(
            select(ClassCode).where(ClassCode.code == candidate, ClassCode.id != existing.id)
        )
        if clash.scalar_one_or_none() is None:
            existing.code = candidate
            await db.flush()
            await db.refresh(existing)
            return existing
    raise RuntimeError("Could not generate a unique class code after 5 attempts")


async def authenticate_student(
    db: AsyncSession, roll_number: str, class_code: str
) -> Optional[Student]:
    """Return the matching Student if (roll_number, class_code) is valid."""
    code_row = await db.execute(select(ClassCode).where(ClassCode.code == class_code.upper()))
    cc = code_row.scalar_one_or_none()
    if cc is None:
        return None

    student = await db.execute(
        select(Student).where(
            Student.teacher_id == cc.teacher_id,
            Student.class_name == cc.class_name,
            Student.section == cc.section,
            Student.roll_number == roll_number,
        )
    )
    return student.scalar_one_or_none()


async def get_student_by_id(db: AsyncSession, student_id: uuid.UUID) -> Optional[Student]:
    result = await db.execute(select(Student).where(Student.id == student_id))
    return result.scalar_one_or_none()

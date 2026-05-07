# Seed script — creates a sample teacher + assignment with questions and rubric.
# Usage: python scripts/seed.py
import asyncio
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

import bcrypt as _bcrypt
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker

from app.config import settings
from app.models.user import User, UserRole
from app.models.assignment import Assignment, AssignmentStatus, Question, RubricCriterion


async def seed() -> None:
    engine = create_async_engine(settings.DATABASE_URL, echo=False)
    Session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async with Session() as db:
        hashed = _bcrypt.hashpw(b"password123", _bcrypt.gensalt()).decode()
        teacher = User(
            email="demo@school.edu",
            hashed_password=hashed,
            full_name="Demo Teacher",
            role=UserRole.teacher,
        )
        db.add(teacher)
        await db.flush()

        assignment = Assignment(
            teacher_id=teacher.id,
            title="Class 10 — Chapter 3 Quiz",
            subject="Mathematics",
            description="Quadratic equations and word problems.",
            total_marks=30,
            status=AssignmentStatus.draft,
        )
        db.add(assignment)
        await db.flush()

        q1 = Question(
            assignment_id=assignment.id,
            question_number=1,
            question_text="Solve: x² - 5x + 6 = 0",
            max_score=10,
            order_index=0,
        )
        db.add(q1)
        await db.flush()

        for text, pts, desc in [
            ("Correct factoring method shown", 4, "Factors correctly into (x-2)(x-3)"),
            ("Both roots identified", 4, "x=2 and x=3 stated"),
            ("Verification step shown", 2, "Substitutes both roots back into equation"),
        ]:
            db.add(RubricCriterion(question_id=q1.id, criterion_text=text, points=pts, description=desc))

        q2 = Question(
            assignment_id=assignment.id,
            question_number=2,
            question_text="A train travels 360 km in 3 hours. What is its speed?",
            max_score=10,
            order_index=1,
        )
        db.add(q2)
        await db.flush()

        for text, pts, desc in [
            ("Correct formula stated (speed = distance / time)", 3, None),
            ("Correct calculation", 5, "360 / 3 = 120 km/h"),
            ("Correct unit stated", 2, "km/h or equivalent"),
        ]:
            db.add(RubricCriterion(question_id=q2.id, criterion_text=text, points=pts, description=desc))

        q3 = Question(
            assignment_id=assignment.id,
            question_number=3,
            question_text="Define the discriminant of a quadratic equation and explain its significance.",
            max_score=10,
            order_index=2,
        )
        db.add(q3)
        await db.flush()

        for text, pts, desc in [
            ("Correct formula: b² - 4ac", 4, None),
            ("Explains 3 cases (positive / zero / negative)", 4, "Nature of roots"),
            ("At least one example given", 2, None),
        ]:
            db.add(RubricCriterion(question_id=q3.id, criterion_text=text, points=pts, description=desc))

        await db.commit()
        print(f"Seeded teacher: demo@school.edu / password123")
        print(f"Assignment: '{assignment.title}' (id={assignment.id})")

    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(seed())

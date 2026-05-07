# Import all models here so Alembic autogenerate can discover them.
from app.models.user import User  # noqa: F401
from app.models.assignment import Assignment, Question, RubricCriterion  # noqa: F401
from app.models.student import Student, Submission, SubmissionPage  # noqa: F401

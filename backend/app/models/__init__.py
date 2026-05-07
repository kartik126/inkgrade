# Import all models here so Alembic autogenerate can discover them.
from app.models.user import User  # noqa: F401
from app.models.assignment import Assignment, Question, RubricCriterion  # noqa: F401
from app.models.student import Student, Submission, SubmissionPage  # noqa: F401
from app.models.htr import HTRResult  # noqa: F401
from app.models.grading import GradingResult, StudentFeedback  # noqa: F401
from app.models.student_portal import ClassCode, SubmissionFlag  # noqa: F401

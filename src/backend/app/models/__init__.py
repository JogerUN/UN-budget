"""Importing this package registers every table in ``Base.metadata``, which is
what ``Base.metadata.create_all(engine)`` and Alembic need.
"""
from app.models.base import Base
from app.models.enums import CategoryType, ExpenseState, IncomeState, PayMethodType
from app.models.user import User
from app.models.category import Category
from app.models.paymethod import PayMethod
from app.models.category_budget import CategoryBudget
from app.models.budget import Budget
from app.models.expense import Expense
from app.models.income import Income

__all__ = [
    "Base",
    "CategoryType",
    "PayMethodType",
    "ExpenseState",
    "IncomeState",
    "User",
    "Category",
    "PayMethod",
    "CategoryBudget",
    "Budget",
    "Expense",
    "Income",
]
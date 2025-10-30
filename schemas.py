from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
from models import Priority, Category

class TodoBase(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    description: Optional[str] = None
    completed: bool = False
    priority: Priority = Priority.MEDIUM
    category: Category = Category.OTHER
    due_date: Optional[datetime] = None
    tags: Optional[str] = None
    favorite: bool = False

class TodoCreate(TodoBase):
    pass

class TodoUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=1, max_length=200)
    description: Optional[str] = None
    completed: Optional[bool] = None
    priority: Optional[Priority] = None
    category: Optional[Category] = None
    due_date: Optional[datetime] = None
    tags: Optional[str] = None
    favorite: Optional[bool] = None

class TodoResponse(TodoBase):
    id: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

class TodoStats(BaseModel):
    total: int
    completed: int
    pending: int
    by_priority: dict
    by_category: dict
    overdue: int

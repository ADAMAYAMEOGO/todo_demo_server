from fastapi import FastAPI, Depends, HTTPException, Query, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime, timedelta
import os
from dotenv import load_dotenv

from database import engine, get_db, Base
from models import Todo, Priority, Category
from schemas import TodoCreate, TodoUpdate, TodoResponse, TodoStats
from auth import (
    authenticate_user, create_access_token, get_current_active_user,
    ACCESS_TOKEN_EXPIRE_MINUTES
)

load_dotenv()

# Create database tables
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Todo API",
    description="A feature-rich Todo List API with FastAPI",
    version="1.0.0"
)

# CORS Configuration
origins = os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def read_root():
    return {
        "message": "Welcome to Todo API",
        "version": "1.0.0",
        "docs": "/docs",
        "auth": "Demo users: demo@todo.app (demo123) or admin@todo.app (admin123)"
    }

@app.post("/token")
async def login(form_data: OAuth2PasswordRequestForm = Depends()):
    """Login endpoint to get access token"""
    user = authenticate_user(form_data.username, form_data.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": user["username"]}, expires_delta=access_token_expires
    )
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": {
            "username": user["username"],
            "email": user["email"],
            "full_name": user["full_name"]
        }
    }

@app.get("/users/me")
async def read_users_me(current_user: dict = Depends(get_current_active_user)):
    """Get current user info"""
    return {
        "username": current_user["username"],
        "email": current_user["email"],
        "full_name": current_user["full_name"]
    }

@app.get("/todos", response_model=List[TodoResponse])
def get_todos(
    skip: int = 0,
    limit: int = 100,
    completed: Optional[bool] = None,
    priority: Optional[Priority] = None,
    category: Optional[Category] = None,
    search: Optional[str] = None,
    favorite: Optional[bool] = None,
    sort_by: str = Query("created_at", regex="^(created_at|updated_at|due_date|priority|title)$"),
    order: str = Query("desc", regex="^(asc|desc)$"),
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_active_user)
):
    """Get all todos with advanced filtering and sorting (requires authentication)"""
    query = db.query(Todo)
    
    if completed is not None:
        query = query.filter(Todo.completed == completed)
    
    if priority is not None:
        query = query.filter(Todo.priority == priority)
    
    if category is not None:
        query = query.filter(Todo.category == category)
    
    if favorite is not None:
        query = query.filter(Todo.favorite == favorite)
    
    if search:
        search_filter = f"%{search}%"
        query = query.filter(
            (Todo.title.ilike(search_filter)) | 
            (Todo.description.ilike(search_filter)) |
            (Todo.tags.ilike(search_filter))
        )
    
    # Sorting
    order_column = getattr(Todo, sort_by)
    if order == "desc":
        query = query.order_by(order_column.desc())
    else:
        query = query.order_by(order_column.asc())
    
    todos = query.offset(skip).limit(limit).all()
    return todos

@app.get("/todos/stats", response_model=TodoStats)
def get_todo_stats(db: Session = Depends(get_db)):
    """Get statistics about todos"""
    total = db.query(Todo).count()
    completed = db.query(Todo).filter(Todo.completed == True).count()
    pending = total - completed
    
    # By priority
    by_priority = {}
    for priority in Priority:
        count = db.query(Todo).filter(Todo.priority == priority).count()
        by_priority[priority.value] = count
    
    # By category
    by_category = {}
    for category in Category:
        count = db.query(Todo).filter(Todo.category == category).count()
        by_category[category.value] = count
    
    # Overdue
    now = datetime.utcnow()
    overdue = db.query(Todo).filter(
        Todo.due_date < now,
        Todo.completed == False
    ).count()
    
    return TodoStats(
        total=total,
        completed=completed,
        pending=pending,
        by_priority=by_priority,
        by_category=by_category,
        overdue=overdue
    )

@app.get("/todos/{todo_id}", response_model=TodoResponse)
def get_todo(todo_id: int, db: Session = Depends(get_db)):
    """Get a specific todo by ID"""
    todo = db.query(Todo).filter(Todo.id == todo_id).first()
    if not todo:
        raise HTTPException(status_code=404, detail="Todo not found")
    return todo

@app.post("/todos", response_model=TodoResponse, status_code=201)
def create_todo(todo: TodoCreate, db: Session = Depends(get_db)):
    """Create a new todo"""
    db_todo = Todo(**todo.model_dump())
    db.add(db_todo)
    db.commit()
    db.refresh(db_todo)
    return db_todo

@app.patch("/todos/{todo_id}", response_model=TodoResponse)
def update_todo(todo_id: int, todo_update: TodoUpdate, db: Session = Depends(get_db)):
    """Update a todo (partial update)"""
    db_todo = db.query(Todo).filter(Todo.id == todo_id).first()
    if not db_todo:
        raise HTTPException(status_code=404, detail="Todo not found")
    
    update_data = todo_update.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(db_todo, key, value)
    
    db_todo.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(db_todo)
    return db_todo

@app.delete("/todos/{todo_id}")
def delete_todo(todo_id: int, db: Session = Depends(get_db)):
    """Delete a todo"""
    db_todo = db.query(Todo).filter(Todo.id == todo_id).first()
    if not db_todo:
        raise HTTPException(status_code=404, detail="Todo not found")
    
    db.delete(db_todo)
    db.commit()
    return {"message": "Todo deleted successfully"}

@app.post("/todos/{todo_id}/toggle")
def toggle_todo(todo_id: int, db: Session = Depends(get_db)):
    """Toggle todo completion status"""
    db_todo = db.query(Todo).filter(Todo.id == todo_id).first()
    if not db_todo:
        raise HTTPException(status_code=404, detail="Todo not found")
    
    db_todo.completed = not db_todo.completed
    db_todo.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(db_todo)
    return db_todo

@app.post("/todos/{todo_id}/favorite")
def toggle_favorite(todo_id: int, db: Session = Depends(get_db)):
    """Toggle todo favorite status"""
    db_todo = db.query(Todo).filter(Todo.id == todo_id).first()
    if not db_todo:
        raise HTTPException(status_code=404, detail="Todo not found")
    
    db_todo.favorite = not db_todo.favorite
    db_todo.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(db_todo)
    return db_todo

@app.delete("/todos")
def delete_completed_todos(db: Session = Depends(get_db)):
    """Delete all completed todos"""
    deleted = db.query(Todo).filter(Todo.completed == True).delete()
    db.commit()
    return {"message": f"Deleted {deleted} completed todos"}

@app.post("/todos/reorder")
def reorder_todos(todo_ids: List[int], db: Session = Depends(get_db)):
    """Reorder todos based on drag & drop"""
    for index, todo_id in enumerate(todo_ids):
        db_todo = db.query(Todo).filter(Todo.id == todo_id).first()
        if db_todo:
            db_todo.order_index = index
            db_todo.updated_at = datetime.utcnow()
    
    db.commit()
    return {"message": "Todos reordered successfully", "order": todo_ids}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

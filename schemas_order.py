from pydantic import BaseModel
from typing import List

class TodoOrder(BaseModel):
    todo_ids: List[int]

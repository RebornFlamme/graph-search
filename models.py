from pydantic import BaseModel
from typing import Optional

class Document: 
    id: Optional[int] = None
    chunk: Optional[str] = None
    text: Optional[str] = None
    author: Optional[str] = None



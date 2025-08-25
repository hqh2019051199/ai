from typing import Optional, List, Literal

from pydantic import BaseModel


class TokenInfo(BaseModel):
    token: str
    user_id: str

# Pydantic模型，表示请求体结构
class ProofreadRequest(BaseModel):
    input_text: Optional[str] = None

class NormalRequest(BaseModel):
    input_text: Optional[str] = None
    


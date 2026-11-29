from pydantic import BaseModel, Field

class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=2000)
    language: str = "auto"
    history: list[dict[str, str]] = []

class LeadCreate(BaseModel):
    name: str = "Demo customer"
    phone: str = ""
    language: str = "English"
    product_interest: str = "Not specified"
    budget: str = "Not specified"
    status: str = "warm"
    notes: str = ""

class CallCreate(BaseModel):
    direction: str = "inbound"
    customer: str = "Demo customer"
    language: str = "English"
    outcome: str = "completed"
    transcript: str = ""
    duration_seconds: int = 0

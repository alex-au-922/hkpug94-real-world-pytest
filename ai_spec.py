from pydantic import BaseModel, Field
from typing import Literal

# Step 4: AI Contract
# We define the structure of what we expect from an AI agent.

class AgentResponse(BaseModel):
    reasoning: str = Field(description="The chain of thought")
    action: Literal["search", "reply", "calculate"]
    confidence: float = Field(ge=0.0, le=1.0)
    content: str

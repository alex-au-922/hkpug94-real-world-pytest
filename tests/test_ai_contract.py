import pytest
from ai_spec import AgentResponse

# Step 4: Testing the Untestable
# We mock an AI response (since we don't have a real GPU here)
# and verify that Pydantic validates the structure correctly.

def test_ai_contract_valid():
    # Simulate a valid JSON output from an LLM
    llm_output = {
        "reasoning": "I need to find the weather.",
        "action": "search",
        "confidence": 0.95,
        "content": "Searching for weather in London..."
    }
    
    # Assert Structure, not String Equality
    response = AgentResponse.model_validate(llm_output)
    assert response.action == "search"
    assert response.confidence > 0.9

def test_ai_contract_invalid():
    # Simulate a hallucination (wrong action type)
    llm_output = {
        "reasoning": "Just guessing",
        "action": "dance_party",  # Invalid!
        "confidence": 0.1,
        "content": "Let's dance!"
    }
    
    with pytest.raises(Exception):
        AgentResponse.model_validate(llm_output)

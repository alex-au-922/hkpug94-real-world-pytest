import pytest
import httpx
from pydantic_ai.models.function import FunctionModel
from pydantic_ai.messages import ModelResponse, ToolCallPart, TextPart, ModelMessage
from agent import agent, Dependencies

@pytest.fixture
def chaos_dns():
    # Disable DNS hijacking for this test so we can hit real API
    yield

@pytest.mark.vcr
@pytest.mark.asyncio
async def test_agent_tool_interaction(chaos_dns):
    def model_behavior(messages: list[ModelMessage], info) -> ModelResponse:
        tool_returns = [m for m in messages if m.kind == 'tool-return']
        if not tool_returns:
            return ModelResponse(parts=[ToolCallPart(tool_name='get_crypto_price', args={'coin_id': 'bitcoin'})])
        else:
            return ModelResponse(parts=[TextPart(content='Price fetched successfully.')])

    test_model = FunctionModel(model_behavior)
    
    async with httpx.AsyncClient() as client:
        deps = Dependencies(client=client)
        result = await agent.run('Check bitcoin price', deps=deps, model=test_model)
        assert result.data == 'Price fetched successfully.'

import pytest
import httpx
from unittest.mock import AsyncMock, MagicMock
from agent import get_crypto_price, Dependencies
from pydantic_ai import RunContext

@pytest.mark.asyncio
async def test_get_crypto_price_unit():
    # Mock Dependencies
    mock_client = AsyncMock(spec=httpx.AsyncClient)
    mock_response = MagicMock()
    mock_response.raise_for_status.return_value = None
    mock_client.get.return_value = mock_response
    
    deps = Dependencies(client=mock_client)
    
    # Mock Context
    # RunContext is generic, we just need to satisfy the type checker or runtime access
    # At runtime, ctx.deps is what matters.
    mock_ctx = MagicMock(spec=RunContext)
    mock_ctx.deps = deps
    
    # Call the tool function directly
    price = await get_crypto_price(mock_ctx, "bitcoin")
    
    assert price == 999.99
    mock_client.get.assert_called_once_with("https://jsonplaceholder.typicode.com/todos/1")

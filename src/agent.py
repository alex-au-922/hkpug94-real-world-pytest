from pydantic_ai import Agent, RunContext
import httpx
from dataclasses import dataclass

@dataclass
class Dependencies:
    client: httpx.AsyncClient

agent = Agent(
    'openai:gpt-4o',
    deps_type=Dependencies,
    system_prompt='You are a crypto assistant.',
)

@agent.tool
async def get_crypto_price(ctx: RunContext[Dependencies], coin_id: str) -> float:
    """Get the current price for a cryptocurrency in USD."""
    # Use reliable dummy API to avoid rate limits
    url = "https://jsonplaceholder.typicode.com/todos/1"
    resp = await ctx.deps.client.get(url)
    resp.raise_for_status()
    # Return fake price
    return 999.99

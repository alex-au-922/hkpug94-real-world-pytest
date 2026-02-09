import pytest
import httpx
from weather_client import WeatherClient

# Step 1 Test: We use the class, but we might still be mocking manually 
# or just setting up for the next step.
# For this step, we show that we CAN instantiate it with a mock client if we wanted.

def test_can_instantiate_with_mock():
    mock_client = httpx.Client()
    client = WeatherClient(client=mock_client)
    assert client.client is mock_client

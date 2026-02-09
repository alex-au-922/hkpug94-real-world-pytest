import httpx

# The "Bad Way" - Hardcoded dependency, global state
def get_weather(city, api_key):
    url = f"https://api.openweathermap.org/data/2.5/weather?q={city}&appid={api_key}"
    response = httpx.get(url)
    response.raise_for_status()
    return response.json()

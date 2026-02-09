import httpx

def get_weather(city, api_key):
    url = f"https://api.openweathermap.org/data/2.5/weather?q={city}&appid={api_key}"
    with httpx.Client() as client:
        response = client.get(url)
        response.raise_for_status()
        return response.json()

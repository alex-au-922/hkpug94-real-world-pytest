import argparse
import sys
import os
from weather_client import WeatherClient
from github_client import GitHubClient

def main():
    parser = argparse.ArgumentParser(description="Pytest Workshop Demo CLI")
    subparsers = parser.add_subparsers(dest="command", help="Command to run")

    # Weather Command
    weather_parser = subparsers.add_parser("weather", help="Get weather for a city")
    weather_parser.add_argument("city", type=str, help="City name")
    # Open-Meteo does not require an API key

    # GitHub Command
    github_parser = subparsers.add_parser("github", help="Get GitHub user info")
    github_parser.add_argument("username", type=str, help="GitHub username")
    github_parser.add_argument("--token", type=str, default=os.getenv("GITHUB_TOKEN"), help="GitHub PAT")

    args = parser.parse_args()

    if args.command == "weather":
        try:
            client = WeatherClient()
            data = client.get_current_weather(args.city)
            
            # Extract data from Open-Meteo structure
            temp = data["current"]["temperature_2m"]
            unit = data["units"]["temperature_2m"]
            print(f"Weather in {data['location']['name']} ({data['location']['country']}): {temp}{unit}")
        except Exception as e:
            print(f"Error fetching weather: {e}")
            sys.exit(1)

    elif args.command == "github":
        try:
            client = GitHubClient(token=args.token)
            user = client.get_user(args.username)
            print(f"User: {user['login']}")
            print(f"Name: {user.get('name', 'N/A')}")
            print(f"Public Repos: {user['public_repos']}")
            print(f"URL: {user['html_url']}")
        except Exception as e:
            print(f"Error fetching GitHub user: {e}")
            sys.exit(1)
    
    else:
        parser.print_help()

if __name__ == "__main__":
    main()

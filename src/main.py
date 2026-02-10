import os
import sys
import click
from weather_client import WeatherClient
from github_client import GitHubClient


@click.group()
def cli():
    """Pytest Workshop Demo CLI"""
    pass


@cli.command()
@click.argument("latitude", type=float)
@click.argument("longitude", type=float)
def weather(latitude: float, longitude: float):
    """Get current weather for given coordinates."""
    try:
        client = WeatherClient()
        data = client.get_current_weather(latitude, longitude)

        current = data.get("current_weather", {})
        temp = current.get("temperature")
        print(f"Temperature: {temp}°C")
    except Exception as e:
        click.echo(f"Error fetching weather: {e}", err=True)
        sys.exit(1)


@cli.command()
@click.argument("username")
@click.option("--token", default=lambda: os.getenv("GITHUB_TOKEN"), help="GitHub PAT")
def github(username: str, token: str):
    """Get GitHub user info."""
    try:
        client = GitHubClient(token=token)
        user = client.get_user(username)
        click.echo(f"User: {user.login}")
        click.echo(f"Name: {user.name or 'N/A'}")
        click.echo(f"Public Repos: {user.public_repos}")
        click.echo(f"URL: {user.html_url}")
    except Exception as e:
        click.echo(f"Error fetching GitHub user: {e}", err=True)
        sys.exit(1)


if __name__ == "__main__":
    cli()

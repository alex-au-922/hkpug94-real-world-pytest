import os
import sys
import click
import httpx
from github_client import GitHubClient


@click.group()
def cli():
    """Pytest Workshop Demo CLI"""
    pass


@cli.command()
@click.argument("username")
@click.option("--token", default=lambda: os.getenv("GITHUB_TOKEN"), help="GitHub PAT")
def github(username: str, token: str):
    """Get GitHub user info."""
    try:
        # Create client with auth configured
        headers = {"Authorization": f"Bearer {token}"} if token else {}
        headers["User-Agent"] = "hkpug94-demo"
        
        with httpx.Client(headers=headers) as http_client:
            client = GitHubClient(client=http_client)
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

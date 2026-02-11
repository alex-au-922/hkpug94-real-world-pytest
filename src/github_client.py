import httpx
from typing import Optional
from pydantic import BaseModel, Field


class GitHubUser(BaseModel):
    """Pydantic model for a GitHub user profile."""
    login: str
    id: int
    url: str
    html_url: str = Field(default="")
    name: Optional[str] = None
    public_repos: int = 0


class GitHubClient:
    """
    A client for interacting with the GitHub API.

    Adheres to 'Integration is Truth' by exposing the HTTP client dependency.
    """

    BASE_URL = "https://api.github.com"
    DEFAULT_HEADERS = {
        "User-Agent": "pytest-workshop-demo",
        "Accept": "application/vnd.github.v3+json",
    }

    def __init__(self, client: httpx.Client):
        """
        Args:
            client: httpx.Client for dependency injection (must be pre-configured with auth).
        """
        self.client = client
        # Ensure default headers are present if not already
        for k, v in self.DEFAULT_HEADERS.items():
            if k not in self.client.headers:
                self.client.headers[k] = v

    def get_user(self, username: str) -> GitHubUser:
        """
        Fetches public profile information for a GitHub user.

        Returns a validated GitHubUser model.
        """
        url = f"{self.BASE_URL}/users/{username}"

        response = self.client.get(url)
        response.raise_for_status()

        return GitHubUser.model_validate(response.json())

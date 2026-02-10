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

    def __init__(self, token: Optional[str] = None, client: Optional[httpx.Client] = None):
        """
        Args:
            token: Optional GitHub PAT.
            client: Optional httpx.Client for dependency injection.
        """
        self.client = client or httpx.Client()
        # Build headers: start from class defaults, add auth if provided
        self.headers = dict(self.DEFAULT_HEADERS)
        if token:
            self.headers["Authorization"] = f"token {token}"

    def get_user(self, username: str) -> GitHubUser:
        """
        Fetches public profile information for a GitHub user.

        Returns a validated GitHubUser model.
        """
        url = f"{self.BASE_URL}/users/{username}"

        response = self.client.get(url, headers=self.headers)
        response.raise_for_status()

        return GitHubUser.model_validate(response.json())

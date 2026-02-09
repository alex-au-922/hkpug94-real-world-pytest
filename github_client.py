import httpx
from typing import Dict, Any, Optional

class GitHubClient:
    """
    A client for interacting with the GitHub API.
    
    Adheres to 'Integration is Truth' by exposing the HTTP client dependency.
    """
    
    BASE_URL = "https://api.github.com"

    def __init__(self, token: Optional[str] = None, client: Optional[httpx.Client] = None):
        """
        Args:
            token: Optional GitHub PAT.
            client: Optional httpx.Client for dependency injection.
        """
        self.token = token
        self.client = client or httpx.Client()
        self.headers = {
            "User-Agent": "pytest-workshop-demo",
            "Accept": "application/vnd.github.v3+json"
        }
        if token:
            self.headers["Authorization"] = f"token {token}"

    def get_user(self, username: str) -> Dict[str, Any]:
        """
        Fetches public profile information for a GitHub user.
        """
        url = f"{self.BASE_URL}/users/{username}"
        
        response = self.client.get(url, headers=self.headers)
        response.raise_for_status()
        
        return response.json()

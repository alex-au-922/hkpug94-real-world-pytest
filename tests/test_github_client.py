import pytest
import httpx
import os
from github_client import GitHubClient, GitHubUser


@pytest.fixture
def github_client():
    # Inject a client. Prefer real token if available (to avoid rate limits), 
    # otherwise anonymous (no auth header) is better than a fake one (which causes 401).
    token = os.getenv("GITHUB_TOKEN")
    headers = {}
    if token:
        headers["Authorization"] = f"Bearer {token}"
        
    http_client = httpx.Client(headers=headers)
    return GitHubClient(http_client)


@pytest.mark.vcr
def test_get_user_integration(github_client):
    """
    Integration test hitting the real GitHub API (recorded via VCR).
    Confirms our client speaks 'GitHub' correctly.
    """
    # 'octocat' is the canonical test user
    user = github_client.get_user("octocat")

    assert isinstance(user, GitHubUser)
    assert user.login == "octocat"
    assert user.id > 0
    assert "github.com" in user.url


@pytest.mark.vcr
def test_get_nonexistent_user(github_client):
    """
    Verify 404 behavior against the real service.
    """
    with pytest.raises(httpx.HTTPStatusError) as excinfo:
        github_client.get_user("this-user-definitely-does-not-exist-12345")

    assert excinfo.value.response.status_code == 404

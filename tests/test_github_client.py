import pytest
import httpx
from github_client import GitHubClient

@pytest.fixture
def github_client():
    # For public endpoints, no token is strictly required for the demo
    return GitHubClient()

@pytest.mark.vcr
def test_get_user_integration(github_client):
    """
    Integration test hitting the real GitHub API (recorded via VCR).
    Confirms our client speaks 'GitHub' correctly.
    """
    # 'octocat' is the canonical test user
    user = github_client.get_user("octocat")
    
    assert user["login"] == "octocat"
    assert "id" in user
    assert "url" in user

@pytest.mark.vcr
def test_get_nonexistent_user(github_client):
    """
    Verify 404 behavior against the real service.
    """
    with pytest.raises(httpx.HTTPStatusError) as excinfo:
        github_client.get_user("this-user-definitely-does-not-exist-12345")
    
    assert excinfo.value.response.status_code == 404

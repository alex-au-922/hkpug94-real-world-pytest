import pytest
from github_client import get_github_user

@pytest.mark.vcr
def test_get_github_user_success():
    username = "octocat"
    data = get_github_user(username)
    assert data["login"] == "octocat"
    assert "id" in data

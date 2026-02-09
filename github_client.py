import httpx

def get_github_user(username):
    url = f"https://api.github.com/users/{username}"
    # Adding a user agent as GitHub API requires it
    headers = {"User-Agent": "pytest-workshop-demo"}
    with httpx.Client() as client:
        response = client.get(url, headers=headers)
        response.raise_for_status()
        return response.json()

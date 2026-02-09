# HookDNS: The "Last Mile" Interception

This module demonstrates how to intercept HTTP/HTTPS traffic at the socket layer in Python, allowing for "Man-in-the-Middle" (MITM) testing without changing application code or requiring root privileges.

## Why use this?

Standard mocking often involves Dependency Injection (replacing `requests.Session`) or changing configuration (setting `endpoint_url="http://localhost"`).

**The Problem:**
- Changing `endpoint_url` changes the `Host` header and often the **Cryptographic Signature** (AWS SigV4).
- Testing against `localhost` is not testing against the real configuration.

**The Solution:**
We patch `socket.getaddrinfo` (DNS) and `socket.socket.connect` (TCP) to transparently redirect traffic destined for the real world to our local test server.

## How it works

1.  **DNS Spoofing**: We intercept DNS lookups. If the code asks for `api.github.com`, we return `127.0.0.1`.
2.  **Port Rewriting**: Since we cannot bind to privileged ports (443) without root, we intercept the `connect()` call. If the code tries to connect to `127.0.0.1:443`, we rewrite the target port to `8888` (our unprivileged mock server).
3.  **SSL Trust**: We use `trustme` to generate a fake Certificate Authority (CA) and inject it into the test process. This allows `httpx` / `requests` to handshake successfully with our local server, believing it is the real `api.github.com`.

## Usage

```python
# tests/conftest.py

@pytest.fixture(autouse=True)
def intercept_traffic(mock_server, ca):
    # Redirect api.github.com -> 127.0.0.1:8888
    # And trust the fake cert
    with ca.cert_pem.tempfile() as ca_bundle:
        os.environ["SSL_CERT_FILE"] = str(ca_bundle)
        with hookdns.block(allow=["localhost"], redirect="127.0.0.1", redirect_port=8888):
            yield
```

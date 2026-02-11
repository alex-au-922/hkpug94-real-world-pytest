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
# tests/test_blackbox.py

def test_perfect_blackbox(httpsserver):
    # 1. Setup Mock Server Response
    httpsserver.serve_content('{"status": "hacked"}', headers={"Content-Type": "application/json"})
    
    real_port = urlparse(httpsserver.url).port
    
    # 2. The Magic
    # - hookdns.hosts: maps api.example.com -> 127.0.0.1
    # - socket_redirect: maps 127.0.0.1:443 -> 127.0.0.1:<random_port>
    with hosts({"api.example.com": "127.0.0.1"}), \
         socket_redirect(target_port=443, destination_port=real_port), \
         trust_cert(httpsserver.ssl_certificate_file):
         
        # 3. Execute Request (Implicit Port 443)
        resp = requests.get("https://api.example.com/foo")
        
        assert resp.status_code == 200
```

### Components

#### `hookdns.hosts`
Patches `socket.getaddrinfo` to return specific IPs for specific hostnames.

#### `socket_redirect`
Patches `socket.socket.connect`. If connecting to `127.0.0.1` on `target_port` (e.g. 443), it redirects to `destination_port` (the random port of the local httpsserver).

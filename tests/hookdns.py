import socket
from contextlib import contextmanager
from unittest.mock import patch

@contextmanager
def block(allow=None, redirect=None):
    """
    Simulates 'hookdns' behavior by patching socket.getaddrinfo.
    
    Args:
        allow (list): List of hostnames to allow (pass-through).
        redirect (str): IP address to redirect blocked traffic to (e.g., '127.0.0.1').
    """
    allow = allow or []
    real_getaddrinfo = socket.getaddrinfo

    def side_effect(host, port, family=0, type=0, proto=0, flags=0):
        if host in allow:
            return real_getaddrinfo(host, port, family, type, proto, flags)
        
        if redirect:
            # Return the redirected IP for the requested host
            return real_getaddrinfo(redirect, port, family, type, proto, flags)
        
        raise RuntimeError(f"Network access denied to {host}:{port}")

    with patch("socket.getaddrinfo", side_effect=side_effect):
        yield

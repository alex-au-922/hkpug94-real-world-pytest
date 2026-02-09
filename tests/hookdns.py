import socket
from contextlib import contextmanager
from unittest.mock import patch

@contextmanager
def block(allow=None, redirect=None, redirect_port=None):
    """
    Simulates 'hookdns' behavior by patching socket.getaddrinfo AND socket.socket.connect.
    
    Args:
        allow (list): List of hostnames to allow.
        redirect (str): IP address to redirect blocked traffic to (e.g., '127.0.0.1').
        redirect_port (int): Optional. If set, redirects traffic to this port.
    """
    allow = allow or []
    real_getaddrinfo = socket.getaddrinfo
    real_connect = socket.socket.connect

    # 1. DNS Spoofing (Host -> IP)
    def side_effect_getaddrinfo(host, port, family=0, type=0, proto=0, flags=0):
        if host in allow:
            return real_getaddrinfo(host, port, family, type, proto, flags)
        
        if redirect:
            # We spoof the DNS to point to localhost
            return real_getaddrinfo(redirect, port, family, type, proto, flags)
        
        raise RuntimeError(f"Network access denied to {host}:{port}")

    # 2. Port Forwarding (443 -> 8888)
    # We need this because we can't bind 443 without root.
    def side_effect_connect(self, address):
        # address is usually a tuple (ip, port)
        ip, port = address
        
        # If we are connecting to our redirect IP, and we have a target port defined
        if ip == redirect and redirect_port:
             # Redirect traffic (e.g. from 443 to 8888)
             # This bridges the "Last Mile" without root!
             address = (ip, redirect_port)
             
        return real_connect(self, address)

    with patch("socket.getaddrinfo", side_effect=side_effect_getaddrinfo):
        with patch("socket.socket.connect", autospec=True, side_effect=side_effect_connect):
            yield

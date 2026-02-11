import socket
from contextlib import contextmanager
from unittest.mock import patch

@contextmanager
def block(allow=None, redirect=None, redirect_port=None):
    """
    Simulates 'hookdns' behavior by patching socket.getaddrinfo AND socket.create_connection.
    
    Args:
        allow (list): List of hostnames to allow.
        redirect (str): IP address to redirect blocked traffic to (e.g., '127.0.0.1').
        redirect_port (int): Optional. If set, redirects traffic to this port.
    """
    allow = allow or []
    real_getaddrinfo = socket.getaddrinfo
    real_create_connection = socket.create_connection

    # 1. DNS Spoofing (Host -> IP)
    def side_effect_getaddrinfo(host, port, family=0, type=0, proto=0, flags=0):
        if host in allow:
            return real_getaddrinfo(host, port, family, type, proto, flags)
        
        if redirect:
            # We spoof the DNS to point to localhost
            return real_getaddrinfo(redirect, port, family, type, proto, flags)
        
        raise RuntimeError(f"Network access denied to {host}:{port}")

    # 2. Port Forwarding (443 -> 8888) via create_connection
    # This covers requests/urllib3.
    def side_effect_create_connection(address, *args, **kwargs):
        # address is (host, port)
        host, port = address
        
        # If we are connecting to our redirect IP
        if host == redirect and redirect_port:
             # Redirect traffic (e.g. from 443 to 8888)
             address = (host, redirect_port)
             
        return real_create_connection(address, *args, **kwargs)

    with patch("socket.getaddrinfo", side_effect=side_effect_getaddrinfo):
        with patch("socket.create_connection", side_effect=side_effect_create_connection):
            yield

@contextmanager
def hosts(host_map):
    """
    Context manager that patches socket.getaddrinfo to map domains to specific IPs.
    host_map: dict of {hostname: ip}
    """
    real_getaddrinfo = socket.getaddrinfo
    
    def side_effect(host, port, family=0, type=0, proto=0, flags=0):
        if host in host_map:
            target_ip = host_map[host]
            # We forward to the real getaddrinfo for the mapped IP
            return real_getaddrinfo(target_ip, port, family, type, proto, flags)
        return real_getaddrinfo(host, port, family, type, proto, flags)
        
    with patch("socket.getaddrinfo", side_effect=side_effect):
        yield

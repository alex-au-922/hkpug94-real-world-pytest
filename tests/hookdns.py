import socket
from contextlib import contextmanager
from unittest.mock import patch

@contextmanager
def block(allow=None, redirect=None, redirect_port=None):
    """
    Simulates 'hookdns' behavior by patching socket.getaddrinfo AND socket.create_connection.
    """
    allow = allow or []
    real_getaddrinfo = socket.getaddrinfo
    real_create_connection = socket.create_connection

    def side_effect_getaddrinfo(host, port, family=0, type=0, proto=0, flags=0):
        if host in allow:
            return real_getaddrinfo(host, port, family, type, proto, flags)
        
        if redirect:
            return real_getaddrinfo(redirect, port, family, type, proto, flags)
        
        raise RuntimeError(f"Network access denied to {host}:{port}")

    def side_effect_create_connection(address, *args, **kwargs):
        # address is (host, port)
        host, port = address
        
        # If we are connecting to our redirect IP
        if host == redirect and redirect_port:
             address = (host, redirect_port)
             
        return real_create_connection(address, *args, **kwargs)

    with patch("socket.getaddrinfo", side_effect=side_effect_getaddrinfo):
        with patch("socket.create_connection", side_effect=side_effect_create_connection):
            yield

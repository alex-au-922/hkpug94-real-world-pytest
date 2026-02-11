import socket
from contextlib import contextmanager
from unittest.mock import patch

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

import pytest
from datetime import timedelta
from token_manager import TokenManager

def test_token_expiration(time_machine):
    # Set initial time
    time_machine.move_to("2024-01-01 10:00:00Z")
    
    token = TokenManager(expires_minutes=30)
    
    # Just created, should be valid
    assert not token.is_expired
    
    # Fast forward 29 minutes
    time_machine.shift(timedelta(minutes=29))
    assert not token.is_expired
    
    # Fast forward another 2 minutes (total 31)
    time_machine.shift(timedelta(minutes=2))
    assert token.is_expired

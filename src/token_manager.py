from datetime import datetime, timedelta, timezone

class TokenManager:
    def __init__(self, expires_minutes: int = 30):
        self.created_at = datetime.now(timezone.utc)
        self.expires_in = timedelta(minutes=expires_minutes)

    @property
    def is_expired(self) -> bool:
        now = datetime.now(timezone.utc)
        return now > (self.created_at + self.expires_in)

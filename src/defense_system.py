from dataclasses import dataclass
from datetime import UTC, date, datetime
from typing import Optional

import httpx
from pydantic import BaseModel
from pydantic_ai import RunContext

from schemas import NasaFeedResponse, NtfyResponse
from service import NEODataClient, NotificationClient


@dataclass
class DepsContext:
    neo_client: httpx.Client
    notification_client: httpx.Client
    notification_topic: str


class AlertStatus(BaseModel):
    has_invoked_alert: bool = False
    reason: str
    error: Optional[str] = None


def scan_sky(ctx: RunContext[DepsContext], date: date) -> NasaFeedResponse:
    # The client doesn't know about Authn and Retry. It just knows 'fetch_asteroid_data'.
    return NEODataClient(ctx.deps.neo_client).fetch_asteroid_data(date)


def now(_: RunContext[DepsContext]) -> datetime:
    return datetime.now(tz=UTC)


def trigger_alert(ctx: RunContext[DepsContext], alert: str) -> NtfyResponse:
    # The client doesn't know about Authn and Retry. It just knows 'trigger_alert'.
    return NotificationClient(
        ctx.deps.notification_client, ctx.deps.notification_topic
    ).send_alert(alert)

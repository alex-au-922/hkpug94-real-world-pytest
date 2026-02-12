import asyncio
import textwrap
import traceback
from datetime import datetime

import click
import httpx
from httpx_auth import QueryApiKey
from pydantic_ai import Agent

from defense_system import AlertStatus, DepsContext, now, scan_sky, trigger_alert
from settings import Settings


@click.command()
@click.option("--model", required=False, help="Model ID", default="openai:gpt-4o")
@click.option(
    "--date",
    required=False,
    help="Date of Data",
    default=datetime.now().strftime("%Y-%m-%d"),
)
def main(model: str, date: str):
    """Run the Planetary Defense System."""

    query_date = datetime.strptime(date, "%Y-%m-%d").date()
    settings = Settings()

    neo_client = httpx.Client(
        timeout=settings.http.default_timeout,
        auth=QueryApiKey(api_key=settings.neo.api_key, query_parameter_name="api_key"),
    )

    notification_client = httpx.Client()

    try:
        agent = Agent(
            model,
            deps_type=DepsContext,
            output_type=AlertStatus,
            system_prompt=textwrap.dedent("""
                You are the Planetary Defense AI. Your mission is to protect Earth from asteroids.

                PROTOCOL:
                1. Check NASA data for today's date using the 'scan_sky' tool.
                2. Get the current system time via 'now' tool.
                3. Analyze any asteroids found. An asteroid is dangerous if it is > 100m in diameter AND marked 'hazardous'.

                CRITICAL TIME RULE:
                4. You must calculate the time until impact.
                    - Compare the asteroid's close approach date (from tool output) with the Current System Time.
                    - If the impact is MORE than 48 hours away, report status as Safe. Do NOT alert.
                    - If the impact is WITHIN 48 hours (or today), proceed to Step 4.

                ACTION:
                5. Always state the reason of your judgement
                6. If there is error during any stage, log the error message

                7. If a dangerous asteroid is imminent (< 48h), you MUST use the 'trigger_alert' tool.
                    - Message: 'IMMINENT THREAT: [Asteroid Name] detected.'
                8. If no threat or threat is distant, just return your reason.
            """),
            tools=[
                scan_sky,
                trigger_alert,
                now,
            ],
        )
        result = asyncio.run(
            agent.run(
                f"Scan the sky for {query_date:%Y-%m-%d}",
                deps=DepsContext(
                    neo_client=neo_client,
                    notification_client=notification_client,
                    notification_topic=settings.notification.topic,
                ),
            )
        )

        # Output to User
        if result.output.error is None and result.output.has_invoked_alert:
            click.echo("⚠️ Status: Dangerous ⚠️")
        elif result.output.error is None:
            click.echo("✅ Status: Safe")
        else:
            click.echo(f"Error: {result.output.error}")

        click.echo(f"Reason: {result.output.reason}")

    except Exception:
        click.echo(f"SYSTEM FAILURE:\n{traceback.format_exc()}", err=True)


if __name__ == "__main__":
    main()

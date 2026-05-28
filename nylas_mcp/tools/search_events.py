"""Search events tool for nylas-mcp."""

from typing import Any

from mcp.server.fastmcp import Context

from nylas_mcp.schemas import SearchEventsInput
from nylas_mcp.client import NylasClient, NylasAPIError


def register_search_events_tool(mcp: Any, nylas_client: NylasClient) -> None:
    """Register the search_events tool with the MCP server."""

    @mcp.tool()
    async def search_events(
        grant_id: str | None,
        calendar_id: str,
        start: int,
        end: int,
        ctx: Context,
    ) -> str:
        """
        Pull calendar events for a specific timeframe. Used to check the user's
        agenda before proposing meeting slots. Requires a calendar_id from
        list_calendars.

        Args:
            grant_id: Nylas grant ID for the connected user.
            calendar_id: The calendar ID to search events for.
            start: Unix timestamp for the window start.
            end: Unix timestamp for the window end.
            ctx: MCP context.

        Returns:
            JSON string containing the list of events.
        """
        resolved_grant_id = grant_id or nylas_client.default_grant_id

        if not resolved_grant_id:
            return '{"error": "grant_id is required when NYLAS_DEFAULT_GRANT_ID is not set"}'

        if not calendar_id:
            return '{"error": "calendar_id is required"}'

        if not start or not end:
            return '{"error": "start and end timestamps are required"}'

        if start >= end:
            return '{"error": "start must be before end"}'

        try:
            params = {
                "calendar_id": calendar_id,
                "start": str(start),
                "end": str(end),
            }

            response = await nylas_client.get(
                endpoint=f"/v3/grants/{resolved_grant_id}/events",
                params=params,
            )

            events = response.get("data", [])

            result = {
                "data": [
                    {
                        "id": event.get("id"),
                        "title": event.get("title"),
                        "status": event.get("status"),
                        "when": event.get("when"),
                        "participants": event.get("participants", []),
                        "location": event.get("location"),
                    }
                    for event in events
                ]
            }

            return str(nylas_client.json.dumps(result))

        except NylasAPIError as e:
            if e.status_code == 429:
                return '{"error": "rate limited, retry in 5s"}'
            return str(nylas_client.json.dumps({"error": e.message}))

        except Exception as e:
            return str(nylas_client.json.dumps({"error": str(e)}))


def input_schema() -> dict[str, Any]:
    """Return the input schema for the search_events tool."""
    return {
        "type": "object",
        "properties": {
            "grant_id": {
                "type": "string",
                "description": "Nylas grant ID for the connected user (defaults to NYLAS_DEFAULT_GRANT_ID env if set)",
            },
            "calendar_id": {
                "type": "string",
                "description": "The calendar ID to search events for",
            },
            "start": {
                "type": "integer",
                "description": "Unix timestamp for the window start",
            },
            "end": {
                "type": "integer",
                "description": "Unix timestamp for the window end",
            },
        },
        "required": ["calendar_id", "start", "end"],
    }

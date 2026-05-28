"""List calendars tool for Nylas MCP server."""

from typing import Any

from mcp.server.fastmcp import Context
from pydantic import BaseModel, Field

from nylas_mcp.client import NylasClient, NylasAPIError
from nylas_mcp.schemas import ListCalendarsInput


async def list_calendars(
    ctx: Context,
    input_data: ListCalendarsInput,
) -> dict[str, Any]:
    """List the user's connected calendars.
    
    Returns each calendar's ID, name, timezone, primary flag, and read-only status.
    Use this before create_event to pick the right calendar.
    """
    client: NylasClient = ctx.request_context.client
    grant_id = input_data.grant_id or client.default_grant_id
    
    if not grant_id:
        return {
            "error": "grant_id is required. Set NYLAS_DEFAULT_GRANT_ID env var or pass grant_id in input."
        }
    
    try:
        response = await client.get(
            endpoint=f"/v3/grants/{grant_id}/calendars"
        )
        
        calendars = response.get("data", [])
        
        return {
            "data": [
                {
                    "id": cal.get("id", ""),
                    "name": cal.get("name", ""),
                    "timezone": cal.get("timezone", ""),
                    "is_primary": cal.get("is_primary", False),
                    "read_only": cal.get("read_only", False),
                }
                for cal in calendars
            ]
        }
        
    except NylasAPIError as e:
        return {
            "error": f"Nylas API error: {e.message}",
            "status_code": e.status_code,
        }
    except Exception as e:
        return {
            "error": f"Unexpected error: {str(e)}",
        }

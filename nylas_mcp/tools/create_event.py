"""Tool: create_event - Schedule a new meeting on the user's calendar."""

from typing import Any, Optional

from pydantic import BaseModel, Field

from nylas_mcp.client import NylasClient


class CreateEventInput(BaseModel):
    """Input schema for create_event tool."""
    grant_id: Optional[str] = Field(
        default=None,
        description="Nylas grant ID for the connected user"
    )
    calendar_id: str = Field(
        description="ID of the calendar to create the event on"
    )
    title: str = Field(
        description="Title of the event"
    )
    start_time: int = Field(
        description="Unix timestamp for event start"
    )
    end_time: int = Field(
        description="Unix timestamp for event end"
    )
    participants: Optional[list[dict[str, Any]]] = Field(
        default=None,
        description="List of participants with email and optional name"
    )
    description: Optional[str] = Field(
        default=None,
        description="Event description"
    )
    location: Optional[str] = Field(
        default=None,
        description="Event location"
    )


def get_input_schema() -> dict[str, Any]:
    """Return the JSON schema for the create_event tool input."""
    return {
        "type": "object",
        "properties": {
            "grant_id": {
                "type": "string",
                "description": "Nylas grant ID for the connected user (defaults to NYLAS_DEFAULT_GRANT_ID env if set)"
            },
            "calendar_id": {
                "type": "string",
                "description": "ID of the calendar to create the event on"
            },
            "title": {
                "type": "string",
                "description": "Title of the event"
            },
            "start_time": {
                "type": "integer",
                "description": "Unix timestamp for event start"
            },
            "end_time": {
                "type": "integer",
                "description": "Unix timestamp for event end"
            },
            "participants": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "email": {"type": "string"},
                        "name": {"type": "string"}
                    },
                    "required": ["email"]
                },
                "description": "List of participants with email and optional name"
            },
            "description": {
                "type": "string",
                "description": "Event description"
            },
            "location": {
                "type": "string",
                "description": "Event location"
            }
        },
        "required": ["calendar_id", "title", "start_time", "end_time"]
    }


async def create_event(client: NylasClient, input_data: CreateEventInput) -> dict[str, Any]:
    """Create a new calendar event.
    
    Args:
        client: NylasClient instance
        input_data: Validated input parameters
        
    Returns:
        Created event data including id, title, status, and when info
    """
    grant_id = client.resolve_grant_id(input_data.grant_id)
    
    calendar_id = input_data.calendar_id
    
    request_body: dict[str, Any] = {
        "title": input_data.title,
        "when": {
            "start_time": input_data.start_time,
            "end_time": input_data.end_time
        }
    }
    
    if input_data.participants:
        request_body["participants"] = input_data.participants
    
    if input_data.description:
        request_body["description"] = input_data.description
    
    if input_data.location:
        request_body["location"] = input_data.location
    
    response = await client.post(
        endpoint=f"/v3/grants/{grant_id}/events",
        params={"calendar_id": calendar_id},
        json_body=request_body
    )
    
    return response

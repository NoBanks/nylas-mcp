"""Nylas MCP Server - Universal email + calendar MCP for AI agents."""

import json
import sys
from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import Tool, TextContent

from nylas_mcp.client import NylasClient, NylasAPIError
from nylas_mcp.schemas import (
    SearchThreadsInput,
    GetThreadInput,
    DraftReplyInput,
    SendMessageInput,
    ListCalendarsInput,
    SearchEventsInput,
    CreateEventInput,
)

APP_NAME = "nylas-mcp"
APP_VERSION = "1.0.0"

server = Server(APP_NAME)

nylas_client: NylasClient | None = None


def get_client() -> NylasClient:
    """Get or initialize the Nylas client."""
    global nylas_client
    if nylas_client is None:
        nylas_client = NylasClient()
    return nylas_client


@server.list_tools()
async def list_tools() -> list[Tool]:
    """List all available MCP tools."""
    return [
        Tool(
            name="search_threads",
            description="Search the user's inbox for email threads matching a query. Standard email search syntax supported (e.g. from:alice@x.com, unread, has:attachment). Returns thread_id + subject + snippet for each match.",
            inputSchema={
                "type": "object",
                "properties": {
                    "grant_id": {
                        "type": "string",
                        "description": "Nylas grant ID for the connected user (defaults to NYLAS_DEFAULT_GRANT_ID env if set)",
                    },
                    "query": {
                        "type": "string",
                        "description": "Email search syntax. Examples: 'unread', 'from:alice', 'subject:invoice has:attachment'",
                    },
                    "limit": {
                        "type": "integer",
                        "default": 20,
                        "minimum": 1,
                        "maximum": 100,
                        "description": "Maximum number of threads to return",
                    },
                },
                "required": [],
            },
        ),
        Tool(
            name="get_thread",
            description="Fetch the full content and chronological message history of a specific email thread. Used after search_threads to read full context before drafting a reply.",
            inputSchema={
                "type": "object",
                "properties": {
                    "grant_id": {
                        "type": "string",
                        "description": "Nylas grant ID for the connected user",
                    },
                    "thread_id": {
                        "type": "string",
                        "description": "The ID of the thread to fetch",
                    },
                },
                "required": ["thread_id"],
            },
        ),
        Tool(
            name="draft_reply",
            description="Stage a draft reply in the user's outbox for manual review. Does NOT send the email. This is the SAFE path for AI-ghostwritten replies. Human reviews and clicks send in their native client (Gmail, Outlook, etc.).",
            inputSchema={
                "type": "object",
                "properties": {
                    "grant_id": {
                        "type": "string",
                        "description": "Nylas grant ID for the connected user",
                    },
                    "reply_to_message_id": {
                        "type": "string",
                        "description": "ID of the message being replied to",
                    },
                    "body": {
                        "type": "string",
                        "description": "HTML body of the drafted reply",
                    },
                    "subject_override": {
                        "type": "string",
                        "description": "Optional override; defaults to original subject with Re: prefix",
                    },
                },
                "required": ["reply_to_message_id", "body"],
            },
        ),
        Tool(
            name="send_message",
            description="Send a new outbound email IMMEDIATELY. Use this only when the user has explicitly authorized auto-send; prefer draft_reply for safety. Returns the sent message metadata.",
            inputSchema={
                "type": "object",
                "properties": {
                    "grant_id": {
                        "type": "string",
                        "description": "Nylas grant ID for the connected user",
                    },
                    "to": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "email": {"type": "string"},
                                "name": {"type": "string"},
                            },
                            "required": ["email"],
                        },
                        "description": "Recipients of the email",
                    },
                    "subject": {
                        "type": "string",
                        "description": "Subject line of the email",
                    },
                    "body": {
                        "type": "string",
                        "description": "HTML body of the email",
                    },
                    "cc": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "email": {"type": "string"},
                                "name": {"type": "string"},
                            },
                        },
                        "description": "CC recipients",
                    },
                    "reply_to_message_id": {
                        "type": "string",
                        "description": "Optional, if this is a reply",
                    },
                },
                "required": ["to", "subject", "body"],
            },
        ),
        Tool(
            name="list_calendars",
            description="List the user's connected calendars. Returns each calendar's ID, name, timezone, primary flag, and read-only status. Use this before create_event to pick the right calendar.",
            inputSchema={
                "type": "object",
                "properties": {
                    "grant_id": {
                        "type": "string",
                        "description": "Nylas grant ID for the connected user",
                    },
                },
                "required": [],
            },
        ),
        Tool(
            name="search_events",
            description="Pull calendar events for a specific timeframe. Used to check the user's agenda before proposing meeting slots. Requires a calendar_id from list_calendars.",
            inputSchema={
                "type": "object",
                "properties": {
                    "grant_id": {
                        "type": "string",
                        "description": "Nylas grant ID for the connected user",
                    },
                    "calendar_id": {
                        "type": "string",
                        "description": "ID of the calendar to search",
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
            },
        ),
        Tool(
            name="create_event",
            description="Schedule a new meeting on the user's calendar and dispatch invitations to participants. Returns the created event with its sync status.",
            inputSchema={
                "type": "object",
                "properties": {
                    "grant_id": {
                        "type": "string",
                        "description": "Nylas grant ID for the connected user",
                    },
                    "calendar_id": {
                        "type": "string",
                        "description": "ID of the calendar to create the event on",
                    },
                    "title": {
                        "type": "string",
                        "description": "Title of the event",
                    },
                    "start_time": {
                        "type": "integer",
                        "description": "Unix timestamp for event start",
                    },
                    "end_time": {
                        "type": "integer",
                        "description": "Unix timestamp for event end",
                    },
                    "participants": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "email": {"type": "string"},
                                "name": {"type": "string"},
                            },
                            "required": ["email"],
                        },
                        "description": "Participants to invite",
                    },
                    "description": {
                        "type": "string",
                        "description": "Event description",
                    },
                    "location": {
                        "type": "string",
                        "description": "Event location",
                    },
                },
                "required": ["calendar_id", "title", "start_time", "end_time"],
            },
        ),
    ]


@server.call_tool()
async def call_tool(name: str, arguments: dict | None) -> list[TextContent]:
    """Handle tool calls from the MCP client."""
    if arguments is None:
        arguments = {}

    client = get_client()

    try:
        if name == "search_threads":
            input_data = SearchThreadsInput(**arguments)
            grant_id = input_data.grant_id or client.get_default_grant_id()
            result = await client.search_threads(
                grant_id=grant_id,
                query=input_data.query,
                limit=input_data.limit,
            )
            return [TextContent(type="text", text=json.dumps(result))]

        elif name == "get_thread":
            input_data = GetThreadInput(**arguments)
            grant_id = input_data.grant_id or client.get_default_grant_id()
            result = await client.get_thread(
                grant_id=grant_id,
                thread_id=input_data.thread_id,
            )
            return [TextContent(type="text", text=json.dumps(result))]

        elif name == "draft_reply":
            input_data = DraftReplyInput(**arguments)
            grant_id = input_data.grant_id or client.get_default_grant_id()
            result = await client.draft_reply(
                grant_id=grant_id,
                reply_to_message_id=input_data.reply_to_message_id,
                body=input_data.body,
                subject_override=input_data.subject_override,
            )
            return [TextContent(type="text", text=json.dumps(result))]

        elif name == "send_message":
            input_data = SendMessageInput(**arguments)
            grant_id = input_data.grant_id or client.get_default_grant_id()
            result = await client.send_message(
                grant_id=grant_id,
                to=input_data.to,
                subject=input_data.subject,
                body=input_data.body,
                cc=input_data.cc,
                reply_to_message_id=input_data.reply_to_message_id,
            )
            return [TextContent(type="text", text=json.dumps(result))]

        elif name == "list_calendars":
            input_data = ListCalendarsInput(**arguments)
            grant_id = input_data.grant_id or client.get_default_grant_id()
            result = await client.list_calendars(grant_id=grant_id)
            return [TextContent(type="text", text=json.dumps(result))]

        elif name == "search_events":
            input_data = SearchEventsInput(**arguments)
            grant_id = input_data.grant_id or client.get_default_grant_id()
            result = await client.search_events(
                grant_id=grant_id,
                calendar_id=input_data.calendar_id,
                start=input_data.start,
                end=input_data.end,
            )
            return [TextContent(type="text", text=json.dumps(result))]

        elif name == "create_event":
            input_data = CreateEventInput(**arguments)
            grant_id = input_data.grant_id or client.get_default_grant_id()
            result = await client.create_event(
                grant_id=grant_id,
                calendar_id=input_data.calendar_id,
                title=input_data.title,
                start_time=input_data.start_time,
                end_time=input_data.end_time,
                participants=input_data.participants,
                description=input_data.description,
                location=input_data.location,
            )
            return [TextContent(type="text", text=json.dumps(result))]

        else:
            error_result = {"error": "Unknown tool: " + name}
            return [TextContent(type="text", text=json.dumps(error_result))]

    except NylasAPIError as e:
        error_result = {
            "error": "Nylas API Error",
            "status_code": e.status_code,
            "message": e.message,
        }
        return [TextContent(type="text", text=json.dumps(error_result))]

    except Exception as e:
        error_result = {"error": "Internal error", "message": str(e)}
        return [TextContent(type="text", text=json.dumps(error_result))]


async def main() -> None:
    """Main entry point for the MCP server."""
    await server.run(
        stdio_server,
        server.create_initialization_options(),
    )


def main_sync() -> None:
    """Synchronous entry point for console script."""
    import asyncio
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        sys.exit(0)


if __name__ == "__main__":
    main_sync()

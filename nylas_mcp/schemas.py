"""Pydantic v2 input schemas for Nylas MCP tools."""

from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, Field


class EmailAddress(BaseModel):
    """Email address with optional name."""

    email: str
    name: Optional[str] = None


class SearchThreadsInput(BaseModel):
    """Input schema for search_threads tool."""

    grant_id: Optional[str] = Field(
        default=None,
        description="Nylas grant ID for the connected user (defaults to NYLAS_DEFAULT_GRANT_ID env if set)"
    )
    query: str = Field(
        default="",
        description="Email search syntax. Examples: 'unread', 'from:alice', 'subject:invoice has:attachment'"
    )
    limit: int = Field(
        default=20,
        ge=1,
        le=100,
        description="Maximum number of threads to return"
    )


class GetThreadInput(BaseModel):
    """Input schema for get_thread tool."""

    grant_id: Optional[str] = Field(
        default=None,
        description="Nylas grant ID for the connected user"
    )
    thread_id: str = Field(
        description="ID of the thread to fetch"
    )


class DraftReplyInput(BaseModel):
    """Input schema for draft_reply tool."""

    grant_id: Optional[str] = Field(
        default=None,
        description="Nylas grant ID for the connected user"
    )
    reply_to_message_id: str = Field(
        description="ID of the message being replied to"
    )
    body: str = Field(
        description="HTML body of the drafted reply"
    )
    subject_override: Optional[str] = Field(
        default=None,
        description="Optional subject override; defaults to original subject with Re: prefix"
    )


class SendMessageInput(BaseModel):
    """Input schema for send_message tool."""

    grant_id: Optional[str] = Field(
        default=None,
        description="Nylas grant ID for the connected user"
    )
    to: list[EmailAddress] = Field(
        description="List of recipients"
    )
    subject: str = Field(
        description="Email subject line"
    )
    body: str = Field(
        description="HTML body of the email"
    )
    cc: Optional[list[EmailAddress]] = Field(
        default=None,
        description="CC recipients"
    )
    reply_to_message_id: Optional[str] = Field(
        default=None,
        description="Optional message ID if this is a reply"
    )


class ListCalendarsInput(BaseModel):
    """Input schema for list_calendars tool."""

    grant_id: Optional[str] = Field(
        default=None,
        description="Nylas grant ID for the connected user"
    )


class SearchEventsInput(BaseModel):
    """Input schema for search_events tool."""

    grant_id: Optional[str] = Field(
        default=None,
        description="Nylas grant ID for the connected user"
    )
    calendar_id: str = Field(
        description="ID of the calendar to search"
    )
    start: int = Field(
        description="Unix timestamp for the window start"
    )
    end: int = Field(
        description="Unix timestamp for the window end"
    )


class ParticipantInput(BaseModel):
    """Event participant with email and optional name."""

    email: str
    name: Optional[str] = None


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
        description="Event title"
    )
    start_time: int = Field(
        description="Unix timestamp for event start"
    )
    end_time: int = Field(
        description="Unix timestamp for event end"
    )
    participants: Optional[list[ParticipantInput]] = Field(
        default=None,
        description="List of participants to invite"
    )
    description: Optional[str] = Field(
        default=None,
        description="Event description"
    )
    location: Optional[str] = Field(
        default=None,
        description="Event location"
    )

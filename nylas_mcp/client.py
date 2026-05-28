"""Nylas MCP Client - Async HTTP client for Nylas v3 REST API."""

import os
import json
from typing import Any, Optional

import httpx


class NylasAPIError(Exception):
    """Custom exception for Nylas API errors."""

    def __init__(self, status_code: int, message: str):
        self.status_code = status_code
        self.message = message
        super().__init__(f"Nylas API Error {status_code}: {message}")


class NylasClient:
    """Async client for Nylas v3 REST API."""

    def __init__(
        self,
        api_key: Optional[str] = None,
        api_base: Optional[str] = None,
        default_grant_id: Optional[str] = None,
    ):
        """Initialize Nylas client.

        Args:
            api_key: Nylas Application API Key (Bearer token).
            api_base: Base URL for Nylas API (defaults to US endpoint).
            default_grant_id: Default grant_id for single-user setups.
        """
        self.api_key = api_key or os.environ.get("NYLAS_API_KEY")
        if not self.api_key:
            raise ValueError("NYLAS_API_KEY is required")

        self.api_base = api_base or os.environ.get(
            "NYLAS_API_BASE", "https://api.us.nylas.com"
        )
        self.default_grant_id = default_grant_id or os.environ.get(
            "NYLAS_DEFAULT_GRANT_ID"
        )

        self._client = httpx.AsyncClient(
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Accept-Encoding": "gzip",
                "Content-Type": "application/json",
            },
            timeout=30.0,
        )

    def _get_grant_id(self, grant_id: Optional[str]) -> str:
        """Resolve grant_id with fallback to default."""
        if grant_id:
            return grant_id
        if self.default_grant_id:
            return self.default_grant_id
        raise ValueError("grant_id is required")

    async def _request(
        self,
        method: str,
        path: str,
        params: Optional[dict] = None,
        json_data: Optional[dict] = None,
    ) -> dict:
        """Make an authenticated request to Nylas API.

        Args:
            method: HTTP method (GET, POST, PUT, etc.).
            path: API endpoint path.
            params: Query parameters.
            json_data: JSON request body.

        Returns:
            Parsed JSON response.

        Raises:
            NylasAPIError: On API errors.
        """
        url = f"{self.api_base}{path}"

        response = await self._client.request(
            method=method,
            url=url,
            params=params,
            json=json_data,
        )

        if response.status_code == 429:
            raise NylasAPIError(
                429, "Rate limited. Retry in 5 seconds."
            )

        if response.status_code >= 400:
            error_body = response.text
            try:
                error_data = response.json()
                error_message = error_data.get("message", error_body)
            except Exception:
                error_message = error_body

            raise NylasAPIError(response.status_code, error_message)

        return response.json()

    async def close(self) -> None:
        """Close the HTTP client."""
        await self._client.aclose()

    # Thread operations

    async def search_threads(
        self,
        grant_id: Optional[str] = None,
        query: Optional[str] = None,
        limit: int = 20,
    ) -> dict:
        """Search email threads.

        Args:
            grant_id: Nylas grant ID for the connected user.
            query: Email search syntax (e.g., 'unread', 'from:alice').
            limit: Maximum number of results (1-100).

        Returns:
            List of matching threads.
        """
        resolved_grant_id = self._get_grant_id(grant_id)
        path = f"/v3/grants/{resolved_grant_id}/threads"

        params = {}
        if query:
            params["q"] = query
        if limit:
            params["limit"] = min(max(1, limit), 100)

        return await self._request("GET", path, params=params)

    async def get_thread(
        self,
        grant_id: Optional[str] = None,
        thread_id: Optional[str] = None,
    ) -> dict:
        """Fetch full content of a specific thread.

        Args:
            grant_id: Nylas grant ID for the connected user.
            thread_id: ID of the thread to fetch.

        Returns:
            Thread with messages.
        """
        resolved_grant_id = self._get_grant_id(grant_id)
        path = f"/v3/grants/{resolved_grant_id}/threads/{thread_id}"

        return await self._request("GET", path)

    # Message operations

    async def draft_reply(
        self,
        grant_id: Optional[str] = None,
        reply_to_message_id: Optional[str] = None,
        body: Optional[str] = None,
        subject_override: Optional[str] = None,
    ) -> dict:
        """Stage a draft reply in the user's outbox.

        Args:
            grant_id: Nylas grant ID for the connected user.
            reply_to_message_id: ID of the message being replied to.
            body: HTML body of the drafted reply.
            subject_override: Optional subject override.

        Returns:
            Draft with ID and thread_id.
        """
        resolved_grant_id = self._get_grant_id(grant_id)
        path = f"/v3/grants/{resolved_grant_id}/drafts"

        request_body: dict[str, Any] = {
            "reply_to_message_id": reply_to_message_id,
            "body": body,
        }

        if subject_override:
            request_body["subject"] = subject_override

        result = await self._request("POST", path, json_data=request_body)
        result["review_url_hint"] = (
            "Check the user's Gmail/Outlook Drafts folder"
        )
        return result

    async def send_message(
        self,
        grant_id: Optional[str] = None,
        to: Optional[list] = None,
        subject: Optional[str] = None,
        body: Optional[str] = None,
        cc: Optional[list] = None,
        reply_to_message_id: Optional[str] = None,
    ) -> dict:
        """Send an email immediately.

        Args:
            grant_id: Nylas grant ID for the connected user.
            to: List of recipients [{email, name}].
            subject: Email subject.
            body: HTML body of the email.
            cc: Optional CC recipients.
            reply_to_message_id: Optional reply-to message ID.

        Returns:
            Sent message metadata.
        """
        resolved_grant_id = self._get_grant_id(grant_id)
        path = f"/v3/grants/{resolved_grant_id}/messages/send"

        request_body: dict[str, Any] = {
            "to": to or [],
            "subject": subject,
            "body": body,
        }

        if cc:
            request_body["cc"] = cc

        if reply_to_message_id:
            request_body["reply_to_message_id"] = reply_to_message_id

        return await self._request("POST", path, json_data=request_body)

    # Calendar operations

    async def list_calendars(
        self,
        grant_id: Optional[str] = None,
    ) -> dict:
        """List user's connected calendars.

        Args:
            grant_id: Nylas grant ID for the connected user.

        Returns:
            List of calendars.
        """
        resolved_grant_id = self._get_grant_id(grant_id)
        path = f"/v3/grants/{resolved_grant_id}/calendars"

        return await self._request("GET", path)

    async def search_events(
        self,
        grant_id: Optional[str] = None,
        calendar_id: Optional[str] = None,
        start: Optional[int] = None,
        end: Optional[int] = None,
    ) -> dict:
        """Pull calendar events for a timeframe.

        Args:
            grant_id: Nylas grant ID for the connected user.
            calendar_id: ID of the calendar to query.
            start: Unix timestamp for window start.
            end: Unix timestamp for window end.

        Returns:
            List of events.
        """
        resolved_grant_id = self._get_grant_id(grant_id)
        path = f"/v3/grants/{resolved_grant_id}/events"

        params: dict[str, Any] = {}
        if calendar_id:
            params["calendar_id"] = calendar_id
        if start is not None:
            params["start"] = start
        if end is not None:
            params["end"] = end

        return await self._request("GET", path, params=params)

    async def create_event(
        self,
        grant_id: Optional[str] = None,
        calendar_id: Optional[str] = None,
        title: Optional[str] = None,
        start_time: Optional[int] = None,
        end_time: Optional[int] = None,
        participants: Optional[list] = None,
        description: Optional[str] = None,
        location: Optional[str] = None,
    ) -> dict:
        """Schedule a new meeting on the user's calendar.

        Args:
            grant_id: Nylas grant ID for the connected user.
            calendar_id: ID of the calendar to create event on.
            title: Event title.
            start_time: Unix timestamp for event start.
            end_time: Unix timestamp for event end.
            participants: List of participants [{email, name}].
            description: Event description.
            location: Event location.

        Returns:
            Created event with sync status.
        """
        resolved_grant_id = self._get_grant_id(grant_id)
        path = f"/v3/grants/{resolved_grant_id}/events"
        params = {}
        if calendar_id:
            params["calendar_id"] = calendar_id

        request_body: dict[str, Any] = {
            "title": title,
            "when": {
                "start_time": start_time,
                "end_time": end_time,
            },
        }

        if participants:
            request_body["participants"] = participants

        if description:
            request_body["description"] = description

        if location:
            request_body["location"] = location

        return await self._request(
            "POST", path, params=params, json_data=request_body
        )

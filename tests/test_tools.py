"""Tests for nylas-mcp tools."""

import pytest
from unittest.mock import AsyncMock, patch, MagicMock
from datetime import datetime

from nylas_mcp.schemas import (
    SearchThreadsInput,
    GetThreadInput,
    DraftReplyInput,
    SendMessageInput,
    ListCalendarsInput,
    SearchEventsInput,
    CreateEventInput,
)
from nylas_mcp.client import NylasClient, NylasAPIError


@pytest.fixture
def mock_env(monkeypatch):
    """Set up mock environment variables."""
    monkeypatch.setenv("NYLAS_API_KEY", "test-api-key-123")
    monkeypatch.setenv("NYLAS_API_BASE", "https://api.us.nylas.com")
    monkeypatch.setenv("NYLAS_DEFAULT_GRANT_ID", "test-grant-id")


@pytest.fixture
def nylas_client(mock_env):
    """Create a NylasClient instance with mocked HTTP client."""
    client = NylasClient()
    client._client = AsyncMock()
    return client


class TestSearchThreads:
    """Tests for search_threads tool."""

    @pytest.mark.asyncio
    async def test_search_threads_basic(self, nylas_client):
        """Test basic thread search."""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "data": [
                {
                    "id": "thread-123",
                    "subject": "Test Email",
                    "unread": True,
                    "snippet": "This is a test snippet...",
                    "message_ids": ["msg-1", "msg-2"],
                    "participants": [
                        {"email": "alice@example.com", "name": "Alice"}
                    ],
                }
            ]
        }
        nylas_client._client.request.return_value = mock_response

        result = await nylas_client.search_threads(
            grant_id="test-grant-id",
            query="from:alice@example.com",
            limit=10,
        )

        assert result["data"][0]["id"] == "thread-123"
        assert result["data"][0]["subject"] == "Test Email"
        assert result["data"][0]["unread"] is True
        nylas_client._client.request.assert_called_once()

    @pytest.mark.asyncio
    async def test_search_threads_with_default_grant_id(self, nylas_client):
        """Test search uses default grant_id from env."""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"data": []}
        nylas_client._client.request.return_value = mock_response

        await nylas_client.search_threads(query="unread")

        call_args = nylas_client._client.request.call_args
        assert "test-grant-id" in call_args[0][0]

    @pytest.mark.asyncio
    async def test_search_threads_unread(self, nylas_client):
        """Test searching for unread threads."""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "data": [
                {
                    "id": "thread-456",
                    "subject": "Urgent Matter",
                    "unread": True,
                    "snippet": "Please respond ASAP...",
                    "message_ids": ["msg-3"],
                    "participants": [],
                }
            ]
        }
        nylas_client._client.request.return_value = mock_response

        result = await nylas_client.search_threads(query="unread")

        assert len(result["data"]) == 1
        assert result["data"][0]["unread"] is True

    @pytest.mark.asyncio
    async def test_search_threads_with_attachment(self, nylas_client):
        """Test searching for threads with attachments."""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "data": [
                {
                    "id": "thread-789",
                    "subject": "Invoice #12345",
                    "unread": False,
                    "snippet": "Please find attached invoice...",
                    "message_ids": ["msg-4"],
                    "participants": [],
                }
            ]
        }
        nylas_client._client.request.return_value = mock_response

        result = await nylas_client.search_threads(query="has:attachment")

        assert result["data"][0]["subject"] == "Invoice #12345"


class TestGetThread:
    """Tests for get_thread tool."""

    @pytest.mark.asyncio
    async def test_get_thread_basic(self, nylas_client):
        """Test fetching a thread by ID."""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "data": {
                "id": "thread-123",
                "subject": "Test Email Thread",
                "messages": [
                    {
                        "id": "msg-1",
                        "from": [{"email": "alice@example.com", "name": "Alice"}],
                        "to": [{"email": "bob@example.com", "name": "Bob"}],
                        "date": 1704067200,
                        "body": "<p>Hello Bob!</p>",
                        "snippet": "Hello Bob!",
                    },
                    {
                        "id": "msg-2",
                        "from": [{"email": "bob@example.com", "name": "Bob"}],
                        "to": [{"email": "alice@example.com", "name": "Alice"}],
                        "date": 1704153600,
                        "body": "<p>Hi Alice!</p>",
                        "snippet": "Hi Alice!",
                    },
                ],
            }
        }
        nylas_client._client.request.return_value = mock_response

        result = await nylas_client.get_thread(
            grant_id="test-grant-id",
            thread_id="thread-123",
        )

        assert result["data"]["id"] == "thread-123"
        assert len(result["data"]["messages"]) == 2
        assert result["data"]["messages"][0]["from"][0]["email"] == "alice@example.com"

    @pytest.mark.asyncio
    async def test_get_thread_requires_thread_id(self, nylas_client):
        """Test that thread_id is required."""
        with pytest.raises(ValueError):
            await nylas_client.get_thread(
                grant_id="test-grant-id",
                thread_id="",
            )

    @pytest.mark.asyncio
    async def test_get_thread_chronological_order(self, nylas_client):
        """Test that messages are returned in chronological order."""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "data": {
                "id": "thread-123",
                "subject": "Conversation",
                "messages": [
                    {
                        "id": "msg-1",
                        "from": [{"email": "a@test.com"}],
                        "to": [{"email": "b@test.com"}],
                        "date": 1000000000,
                        "body": "First",
                        "snippet": "First",
                    },
                    {
                        "id": "msg-2",
                        "from": [{"email": "b@test.com"}],
                        "to": [{"email": "a@test.com"}],
                        "date": 1000000100,
                        "body": "Second",
                        "snippet": "Second",
                    },
                ],
            }
        }
        nylas_client._client.request.return_value = mock_response

        result = await nylas_client.get_thread(
            grant_id="test-grant-id",
            thread_id="thread-123",
        )

        assert result["data"]["messages"][0]["date"] < result["data"]["messages"][1]["date"]


class TestDraftReply:
    """Tests for draft_reply tool."""

    @pytest.mark.asyncio
    async def test_draft_reply_basic(self, nylas_client):
        """Test creating a draft reply."""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "data": {
                "id": "draft-456",
                "thread_id": "thread-123",
                "subject": "Re: Test Email",
            }
        }
        nylas_client._client.request.return_value = mock_response

        result = await nylas_client.draft_reply(
            grant_id="test-grant-id",
            reply_to_message_id="msg-123",
            body="<p>Thank you for your email!</p>",
        )

        assert result["data"]["id"] == "draft-456"
        assert result["data"]["thread_id"] == "thread-123"
        assert "review_url_hint" in result

    @pytest.mark.asyncio
    async def test_draft_reply_with_subject_override(self, nylas_client):
        """Test draft reply with custom subject."""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "data": {
                "id": "draft-789",
                "thread_id": "thread-123",
                "subject": "Custom Subject Line",
            }
        }
        nylas_client._client.request.return_value = mock_response

        result = await nylas_client.draft_reply(
            grant_id="test-grant-id",
            reply_to_message_id="msg-123",
            body="<p>Reply content</p>",
            subject_override="Custom Subject Line",
        )

        assert result["data"]["subject"] == "Custom Subject Line"

    @pytest.mark.asyncio
    async def test_draft_reply_requires_message_id(self, nylas_client):
        """Test that reply_to_message_id is required."""
        with pytest.raises(ValueError):
            await nylas_client.draft_reply(
                grant_id="test-grant-id",
                reply_to_message_id="",
                body="<p>Content</p>",
            )

    @pytest.mark.asyncio
    async def test_draft_reply_returns_review_hint(self, nylas_client):
        """Test that draft reply includes review hint."""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "data": {
                "id": "draft-123",
                "thread_id": "thread-456",
                "subject": "Re: Hello",
            }
        }
        nylas_client._client.request.return_value = mock_response

        result = await nylas_client.draft_reply(
            grant_id="test-grant-id",
            reply_to_message_id="msg-123",
            body="<p>Test</p>",
        )

        assert "Gmail" in result["review_url_hint"] or "Drafts" in result["review_url_hint"]


class TestSendMessage:
    """Tests for send_message tool."""

    @pytest.mark.asyncio
    async def test_send_message_basic(self, nylas_client):
        """Test sending a new message."""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "data": {
                "id": "sent-msg-123",
                "thread_id": "thread-new-456",
                "date": 1704067200,
            }
        }
        nylas_client._client.request.return_value = mock_response

        result = await nylas_client.send_message(
            grant_id="test-grant-id",
            to=[{"email": "recipient@example.com", "name": "Recipient"}],
            subject="Test Subject",
            body="<p>This is a test message.</p>",
        )

        assert result["data"]["id"] == "sent-msg-123"
        assert result["data"]["thread_id"] == "thread-new-456"

    @pytest.mark.asyncio
    async def test_send_message_with_cc(self, nylas_client):
        """Test sending a message with CC."""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "data": {
                "id": "sent-msg-789",
                "thread_id": "thread-cc",
                "date": 1704067200,
            }
        }
        nylas_client._client.request.return_value = mock_response

        result = await nylas_client.send_message(
            grant_id="test-grant-id",
            to=[{"email": "primary@example.com"}],
            cc=[{"email": "cc@example.com", "name": "CC Person"}],
            subject="With CC",
            body="<p>Message with CC</p>",
        )

        assert result["data"]["id"] == "sent-msg-789"

    @pytest.mark.asyncio
    async def test_send_message_as_reply(self, nylas_client):
        """Test sending a message as a reply to existing thread."""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "data": {
                "id": "reply-msg-001",
                "thread_id": "thread-123",
                "date": 1704067200,
            }
        }
        nylas_client._client.request.return_value = mock_response

        result = await nylas_client.send_message(
            grant_id="test-grant-id",
            to=[{"email": "original@sender.com"}],
            subject="Re: Original Thread",
            body="<p>My reply</p>",
            reply_to_message_id="msg-original-123",
        )

        assert result["data"]["thread_id"] == "thread-123"

    @pytest.mark.asyncio
    async def test_send_message_requires_to(self, nylas_client):
        """Test that 'to' field is required."""
        with pytest.raises(ValueError):
            await nylas_client.send_message(
                grant_id="test-grant-id",
                to=[],
                subject="Test",
                body="<p>Test</p>",
            )

    @pytest.mark.asyncio
    async def test_send_message_requires_subject(self, nylas_client):
        """Test that subject is required."""
        with pytest.raises(ValueError):
            await nylas_client.send_message(
                grant_id="test-grant-id",
                to=[{"email": "test@example.com"}],
                subject="",
                body="<p>Test</p>",
            )


class TestListCalendars:
    """Tests for list_calendars tool."""

    @pytest.mark.asyncio
    async def test_list_calendars_basic(self, nylas_client):
        """Test listing calendars."""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "data": [
                {
                    "id": "cal-primary-123",
                    "name": "Primary Calendar",
                    "timezone": "America/New_York",
                    "is_primary": True,
                    "read_only": False,
                },
                {
                    "id": "cal-work-456",
                    "name": "Work Calendar",
                    "timezone": "America/New_York",
                    "is_primary": False,
                    "read_only": False,
                },
            ]
        }
        nylas_client._client.request.return_value = mock_response

        result = await nylas_client.list_calendars(grant_id="test-grant-id")

        assert len(result["data"]) == 2
        assert result["data"][0]["is_primary"] is True
        assert result["data"][0]["name"] == "Primary Calendar"

    @pytest.mark.asyncio
    async def test_list_calendars_identifies_primary(self, nylas_client):
        """Test that primary calendar is correctly identified."""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "data": [
                {
                    "id": "cal-1",
                    "name": "Personal",
                    "timezone": "UTC",
                    "is_primary": False,
                    "read_only": False,
                },
                {
                    "id": "cal-2",
                    "name": "Main",
                    "timezone": "UTC",
                    "is_primary": True,
                    "read_only": False,
                },
            ]
        }
        nylas_client._client.request.return_value = mock_response

        result = await nylas_client.list_calendars(grant_id="test-grant-id")

        primary_cals = [c for c in result["data"] if c["is_primary"]]
        assert len(primary_cals) == 1
        assert primary_cals[0]["name"] == "Main"

    @pytest.mark.asyncio
    async def test_list_calendars_shows_read_only(self, nylas_client):
        """Test that read-only calendars are identified."""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "data": [
                {
                    "id": "cal-shared",
                    "name": "Shared Team Calendar",
                    "timezone": "UTC",
                    "is_primary": False,
                    "read_only": True,
                }
            ]
        }
        nylas_client._client.request.return_value = mock_response

        result = await nylas_client.list_calendars(grant_id="test-grant-id")

        assert result["data"][0]["read_only"] is True


class TestSearchEvents:
    """Tests for search_events tool."""

    @pytest.mark.asyncio
    async def test_search_events_basic(self, nylas_client):
        """Test searching events in a time range."""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "data": [
                {
                    "id": "event-123",
                    "title": "Team Meeting",
                    "status": "confirmed",
                    "when": {"start_time": 1704153600, "end_time": 1704157200},
                    "participants": [
                        {"email": "alice@example.com", "name": "Alice", "status": "yes"}
                    ],
                    "location": "Conference Room A",
                }
            ]
        }
        nylas_client._client.request.return_value = mock_response

        result = await nylas_client.search_events(
            grant_id="test-grant-id",
            calendar_id="cal-primary-123",
            start=1704153600,
            end=1704157200,
        )

        assert result["data"][0]["id"] == "event-123"
        assert result["data"][0]["title"] == "Team Meeting"
        assert result["data"][0]["when"]["start_time"] == 1704153600

    @pytest.mark.asyncio
    async def test_search_events_requires_calendar_id(self, nylas_client):
        """Test that calendar_id is required."""
        with pytest.raises(ValueError):
            await nylas_client.search_events(
                grant_id="test-grant-id",
                calendar_id="",
                start=1704153600,
                end=1704157200,
            )

    @pytest.mark.asyncio
    async def test_search_events_requires_time_range(self, nylas_client):
        """Test that start and end times are required."""
        with pytest.raises(ValueError):
            await nylas_client.search_events(
                grant_id="test-grant-id",
                calendar_id="cal-123",
                start=0,
                end=0,
            )

    @pytest.mark.asyncio
    async def test_search_events_shows_participants(self, nylas_client):
        """Test that event participants are returned."""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "data": [
                {
                    "id": "event-456",
                    "title": "Project Review",
                    "status": "confirmed",
                    "when": {"start_time": 1704240000, "end_time": 1704243600},
                    "participants": [
                        {"email": "bob@example.com", "name": "Bob", "status": "yes"},
                        {"email": "carol@example.com", "name": "Carol", "status": "maybe"},
                    ],
                    "location": "Zoom",
                }
            ]
        }
        nylas_client._client.request.return_value = mock_response

        result = await nylas_client.search_events(
            grant_id="test-grant-id",
            calendar_id="cal-work-456",
            start=1704240000,
            end=1704243600,
        )

        assert len(result["data"][0]["participants"]) == 2


class TestCreateEvent:
    """Tests for create_event tool."""

    @pytest.mark.asyncio
    async def test_create_event_basic(self, nylas_client):
        """Test creating a basic event."""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "data": {
                "id": "event-new-789",
                "title": "New Meeting",
                "status": "confirmed",
                "when": {"start_time": 1704336000, "end_time": 1704339600},
            }
        }
        nylas_client._client.request.return_value = mock_response

        result = await nylas_client.create_event(
            grant_id="test-grant-id",
            calendar_id="cal-primary-123",
            title="New Meeting",
            start_time=1704336000,
            end_time=1704339600,
        )

        assert result["data"]["id"] == "event-new-789"
        assert result["data"]["title"] == "New Meeting"

    @pytest.mark.asyncio
    async def test_create_event_with_participants(self, nylas_client):
        """Test creating an event with participants."""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "data": {
                "id": "event-with-guests",
                "title": "Team Sync",
                "status": "confirmed",
                "when": {"start_time": 1704422400, "end_time": 1704426000},
            }
        }
        nylas_client._client.request.return_value = mock_response

        result = await nylas_client.create_event(
            grant_id="test-grant-id",
            calendar_id="cal-work-456",
            title="Team Sync",
            start_time=1704422400,
            end_time=1704426000,
            participants=[
                {"email": "alice@example.com", "name": "Alice"},
                {"email": "bob@example.com", "name": "Bob"},
            ],
        )

        assert result["data"]["id"] == "event-with-guests"

    @pytest.mark.asyncio
    async def test_create_event_with_location(self, nylas_client):
        """Test creating an event with location."""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "data": {
                "id": "event-location",
                "title": "On-site Meeting",
                "status": "confirmed",
                "when": {"start_time": 1704508800, "end_time": 1704512400},
            }
        }
        nylas_client._client.request.return_value = mock_response

        result = await nylas_client.create_event(
            grant_id="test-grant-id",
            calendar_id="cal-primary-123",
            title="On-site Meeting",
            start_time=1704508800,
            end_time=1704512400,
            location="123 Main Street, Office 4B",
        )

        assert result["data"]["id"] == "event-location"

    @pytest.mark.asyncio
    async def test_create_event_with_description(self, nylas_client):
        """Test creating an event with description."""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "data": {
                "id": "event-desc",
                "title": "Project Kickoff",
                "status": "confirmed",
                "when": {"start_time": 1704595200, "end_time": 1704598800},
            }
        }
        nylas_client._client.request.return_value = mock_response

        result = await nylas_client.create_event(
            grant_id="test-grant-id",
            calendar_id="cal-work-456",
            title="Project Kickoff",
            start_time=1704595200,
            end_time=1704598800,
            description="Initial planning session for Q2 project",
        )

        assert result["data"]["id"] == "event-desc"

    @pytest.mark.asyncio
    async def test_create_event_requires_calendar_id(self, nylas_client):
        """Test that calendar_id is required."""
        with pytest.raises(ValueError):
            await nylas_client.create_event(
                grant_id="test-grant-id",
                calendar_id="",
                title="Test Event",
                start_time=1704336000,
                end_time=1704339600,
            )

    @pytest.mark.asyncio
    async def test_create_event_requires_title(self, nylas_client):
        """Test that title is required."""
        with pytest.raises(ValueError):
            await nylas_client.create_event(
                grant_id="test-grant-id",
                calendar_id="cal-123",
                title="",
                start_time=1704336000,
                end_time=1704339600,
            )

    @pytest.mark.asyncio
    async def test_create_event_requires_time_range(self, nylas_client):
        """Test that start_time and end_time are required."""
        with pytest.raises(ValueError):
            await nylas_client.create_event(
                grant_id="test-grant-id",
                calendar_id="cal-123",
                title="Test Event",
                start_time=0,
                end_time=0,
            )


class TestNylasAPIError:
    """Tests for NylasAPIError exception."""

    def test_api_error_has_status_code(self):
        """Test that NylasAPIError includes status code."""
        error = NylasAPIError(status_code=404, message="Not found")
        assert error.status_code == 404
        assert error.message == "Not found"

    def test_api_error_string_representation(self):
        """Test string representation of NylasAPIError."""
        error = NylasAPIError(status_code=500, message="Server error")
        assert "500" in str(error)
        assert "Server error" in str(error)


class TestRateLimiting:
    """Tests for rate limiting behavior."""

    @pytest.mark.asyncio
    async def test_rate_limit_returns_error(self, nylas_client):
        """Test that 429 response returns rate limit error."""
        mock_response = MagicMock()
        mock_response.status_code = 429
        mock_response.json.return_value = {"error": "Rate limit exceeded"}
        nylas_client._client.request.return_value = mock_response

        result = await nylas_client.search_threads(
            grant_id="test-grant-id",
            query="test",
        )

        assert "error" in result
        assert "rate" in result["error"].lower()


class TestAuthHeaders:
    """Tests for authentication headers."""

    @pytest.mark.asyncio
    async def test_bearer_token_in_headers(self, nylas_client):
        """Test that Authorization header is set correctly."""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"data": []}
        nylas_client._client.request.return_value = mock_response

        await nylas_client.list_calendars(grant_id="test-grant-id")

        call_kwargs = nylas_client._client.request.call_args[1]
        assert "Authorization" in call_kwargs.get("headers", {})
        assert call_kwargs["headers"]["Authorization"] == "Bearer test-api-key-123"

    @pytest.mark.asyncio
    async def test_gzip_encoding_header(self, nylas_client):
        """Test that Accept-Encoding header is set for gzip."""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"data": []}
        nylas_client._client.request.return_value = mock_response

        await nylas_client.list_calendars(grant_id="test-grant-id")

        call_kwargs = nylas_client._client.request.call_args[1]
        assert "Accept-Encoding" in call_kwargs.get("headers", {})
        assert "gzip" in call_kwargs["headers"]["Accept-Encoding"]


class TestDefaultGrantId:
    """Tests for default grant_id fallback."""

    @pytest.mark.asyncio
    async def test_uses_env_grant_id_when_omitted(self, nylas_client):
        """Test that default grant_id from env is used when omitted."""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"data": []}
        nylas_client._client.request.return_value = mock_response

        await nylas_client.list_calendars()

        call_args = nylas_client._client.request.call_args[0][0]
        assert "test-grant-id" in call_args

    @pytest.mark.asyncio
    async def test_explicit_grant_id_overrides_default(self, nylas_client):
        """Test that explicit grant_id overrides env default."""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"data": []}
        nylas_client._client.request.return_value = mock_response

        await nylas_client.list_calendars(grant_id="custom-grant-id")

        call_args = nylas_client._client.request.call_args[0][0]
        assert "custom-grant-id" in call_args
        assert "test-grant-id" not in call_args


class TestSchemaValidation:
    """Tests for Pydantic schema validation."""

    def test_search_threads_input_defaults(self):
        """Test SearchThreadsInput default values."""
        inp = SearchThreadsInput(query="test")
        assert inp.limit == 20
        assert inp.grant_id is None

    def test_search_threads_input_limit_bounds(self):
        """Test SearchThreadsInput limit bounds."""
        inp = SearchThreadsInput(query="test", limit=50)
        assert inp.limit == 50

        with pytest.raises(ValueError):
            SearchThreadsInput(query="test", limit=0)

        with pytest.raises(ValueError):
            SearchThreadsInput(query="test", limit=101)

    def test_get_thread_input_requires_thread_id(self):
        """Test GetThreadInput requires thread_id."""
        with pytest.raises(ValueError):
            GetThreadInput(thread_id="")

    def test_draft_reply_input_requires_fields(self):
        """Test DraftReplyInput required fields."""
        with pytest.raises(ValueError):
            DraftReplyInput(reply_to_message_id="", body="<p>Test</p>")

        with pytest.raises(ValueError):
            DraftReplyInput(reply_to_message_id="msg-123", body="")

    def test_send_message_input_requires_fields(self):
        """Test SendMessageInput required fields."""
        with pytest.raises(ValueError):
            SendMessageInput(
                to=[],
                subject="Test",
                body="<p>Test</p>",
            )

    def test_search_events_input_requires_fields(self):
        """Test SearchEventsInput required fields."""
        with pytest.raises(ValueError):
            SearchEventsInput(calendar_id="", start=100, end=200)

    def test_create_event_input_requires_fields(self):
        """Test CreateEventInput required fields."""
        with pytest.raises(ValueError):
            CreateEventInput(
                calendar_id="cal-123",
                title="",
                start_time=100,
                end_time=200,
            )

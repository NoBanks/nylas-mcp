"""Search threads tool for nylas-mcp."""

from typing import Any

from mcp.server.fastmcp import Context

from nylas_mcp.client import NylasClient, NylasAPIError
from nylas_mcp.schemas import SearchThreadsInput


def register_search_threads(mcp, nylas_client: NylasClient) -> None:
    """Register the search_threads tool with the MCP server."""

    @mcp.tool()
    async def search_threads(
        grant_id: str | None = None,
        query: str | None = None,
        limit: int = 20,
        ctx: Context | None = None,
    ) -> str:
        """
        Search the user's inbox for email threads matching a query.

        Standard email search syntax supported (e.g. 'from:alice@x.com', 'unread', 'has:attachment').
        Returns thread_id + subject + snippet for each match.

        Args:
            grant_id: Nylas grant ID for the connected user (defaults to NYLAS_DEFAULT_GRANT_ID env if set).
            query: Email search syntax. Examples: 'unread', 'from:alice', 'subject:invoice has:attachment'.
            limit: Maximum number of threads to return (1-100, default 20).

        Returns:
            JSON string containing list of matching threads with id, subject, unread status, snippet, message_ids, and participants.
        """
        try:
            effective_grant_id = nylas_client.get_effective_grant_id(grant_id)
            if not effective_grant_id:
                return '{"error": "grant_id is required. Set NYLAS_DEFAULT_GRANT_ID env var or pass grant_id parameter."}'

            if limit < 1:
                limit = 1
            elif limit > 100:
                limit = 100

            params: dict[str, Any] = {"limit": limit}
            if query:
                params["q"] = query

            response = await nylas_client.get(
                endpoint=f"/v3/grants/{effective_grant_id}/threads",
                params=params,
            )

            threads = response.get("data", [])
            result: dict[str, Any] = {"data": []}

            for thread in threads:
                thread_data: dict[str, Any] = {
                    "id": thread.get("id", ""),
                    "subject": thread.get("subject", ""),
                    "unread": thread.get("unread", False),
                    "snippet": thread.get("snippet", ""),
                    "message_ids": thread.get("message_ids", []),
                    "participants": thread.get("participants", []),
                }
                result["data"].append(thread_data)

            return json.dumps(result, indent=2)

        except NylasAPIError as e:
            if e.status_code == 429:
                return '{"error": "rate limited, retry in 5s"}'
            return json.dumps({"error": f"Nylas API error: {e.message}"})

        except Exception as e:
            return json.dumps({"error": f"Unexpected error: {str(e)}"})


import json

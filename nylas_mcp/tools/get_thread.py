"""Tool: get_thread - Fetch full thread content and message history."""

from typing import Any

from mcp.server.fastmcp import Context

from nylas_mcp.client import NylasClient, NylasAPIError
from nylas_mcp.schemas import GetThreadInput


def register_get_thread(mcp, nylas_client: NylasClient) -> None:
    """Register the get_thread tool with the MCP server."""

    @mcp.tool()
    async def get_thread(
        input: GetThreadInput,
        context: Context,
    ) -> str:
        """
        Fetch the full content and chronological message history of a specific email thread.
        Used after search_threads to read full context before drafting a reply.

        Args:
            input: Tool input containing grant_id and thread_id.
            context: MCP context.

        Returns:
            JSON string with thread data including all messages.
        """
        grant_id = input.grant_id or nylas_client.default_grant_id
        thread_id = input.thread_id

        if not grant_id:
            error_result = {
                "error": "grant_id is required. Set NYLAS_DEFAULT_GRANT_ID env var or pass grant_id explicitly."
            }
            return json.dumps(error_result)

        if not thread_id:
            error_result = {"error": "thread_id is required"}
            return json.dumps(error_result)

        try:
            result = await nylas_client.get_thread(grant_id, thread_id)
            return json.dumps(result)

        except NylasAPIError as e:
            error_result = {
                "error": "Nylas API error",
                "status_code": e.status_code,
                "message": e.message,
            }
            return json.dumps(error_result)

        except Exception as e:
            error_result = {"error": "Unexpected error", "message": str(e)}
            return json.dumps(error_result)


import json

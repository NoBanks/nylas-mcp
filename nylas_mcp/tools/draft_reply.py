"""Draft reply tool for nylas-mcp."""

from typing import Any

from mcp.server.fastmcp import FastMCP

from nylas_mcp.schemas import DraftReplyInput


def register_draft_reply_tool(mcp: FastMCP) -> None:
    """Register the draft_reply tool with the MCP server."""

    @mcp.tool()
    async def draft_reply(
        grant_id: str | None,
        reply_to_message_id: str,
        body: str,
        subject_override: str | None = None,
    ) -> dict[str, Any]:
        """
        Stage a draft reply in the user's outbox for manual review.

        Does NOT send the email. This is the SAFE path for AI-ghostwritten replies.
        Human reviews and clicks send in their native client (Gmail, Outlook, etc.).

        Args:
            grant_id: Nylas grant ID for the connected user.
            reply_to_message_id: ID of the message being replied to.
            body: HTML body of the drafted reply.
            subject_override: Optional override; defaults to original subject with Re: prefix.

        Returns:
            Draft metadata including id, thread_id, subject, and review hint.
        """
        from nylas_mcp.client import get_nylas_client

        client = get_nylas_client()

        request_body: dict[str, Any] = {
            "reply_to_message_id": reply_to_message_id,
            "body": body,
        }

        if subject_override is not None:
            request_body["subject"] = subject_override

        result = await client.post(
            endpoint=f"/v3/grants/{grant_id}/drafts",
            request_body=request_body,
        )

        return {
            "data": result.get("data", {}),
            "review_url_hint": "Check the user's Gmail/Outlook Drafts folder",
        }

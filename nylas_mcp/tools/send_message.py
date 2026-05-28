"""Send message tool for Nylas MCP server."""

from typing import Any

from mcp.server.fastmcp import Context

from nylas_mcp.client import NylasClient, NylasAPIError
from nylas_mcp.schemas import SendMessageInput


async def send_message(
    ctx: Context,
    input_data: SendMessageInput,
) -> dict[str, Any]:
    """Send a new outbound email immediately.
    
    Use this only when the user has explicitly authorized auto-send.
    Prefer draft_reply for safety.
    """
    client: NylasClient = ctx.request_context.client.state.nylas_client
    
    try:
        result = await client.send_message(
            grant_id=input_data.grant_id,
            to=input_data.to,
            subject=input_data.subject,
            body=input_data.body,
            cc=input_data.cc,
            reply_to_message_id=input_data.reply_to_message_id,
        )
        return {
            "content": [
                {
                    "type": "text",
                    "text": "Message sent successfully.",
                }
            ],
            "data": result,
        }
    except NylasAPIError as e:
        return {
            "content": [
                {
                    "type": "text",
                    "text": f"Failed to send message: {e.message}",
                }
            ],
            "isError": True,
        }

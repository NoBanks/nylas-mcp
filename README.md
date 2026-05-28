# nylas-mcp

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![MCP](https://img.shields.io/badge/MCP-compatible-green.svg)](https://modelcontextprotocol.io)

MCP server for [Nylas v3](https://nylas.com), the universal email + calendar API. 7 tools for inbox triage, thread reading, draft replies, sending, calendar listing, agenda search, event creation. The default agent rail for email + calendar across Gmail, Outlook, iCloud, and Exchange.

As of May 2026, Nylas does not have an official MCP server. This is the community-built rail to fill that gap.

## The 7 tools

| Tool | Purpose |
|---|---|
| `search_threads` | Search inbox with email syntax (from:, subject:, has:attachment, unread, etc.) |
| `get_thread` | Read full content of a specific thread, all messages chronologically |
| `draft_reply` | Stage a draft reply in the user's outbox for manual review (safe path) |
| `send_message` | Send an outbound email immediately (auto-send, use with caution) |
| `list_calendars` | List all connected calendars with timezone + primary flag |
| `search_events` | Pull calendar events for a specific timeframe |
| `create_event` | Schedule a new meeting + dispatch invites to participants |

## Install

```bash
pip install nylas-mcp
```

## Configure

```bash
export NYLAS_API_KEY="your-nylas-application-api-key"
export NYLAS_DEFAULT_GRANT_ID="your-grant-id"  # optional, for single-user setups
```

Get a Nylas API key + grant_id at [dashboard.nylas.com](https://dashboard.nylas.com). The grant_id represents one connected user's email + calendar account.

## Use with Claude Desktop

```json
{
  "mcpServers": {
    "nylas": {
      "command": "nylas-mcp",
      "env": {
        "NYLAS_API_KEY": "your-nylas-app-api-key",
        "NYLAS_DEFAULT_GRANT_ID": "your-grant-id-optional"
      }
    }
  }
}
```

Restart Claude Desktop. The 7 Nylas tools are now available.

## Use case: AI personal assistant for email + calendar

Typical agent flow:

1. Call `search_threads("from:client@x.com unread")` to find recent client messages
2. Call `get_thread(thread_id)` to read full context
3. Call `draft_reply(reply_to_message_id, body)` to stage a response in user's Drafts (user reviews before send)
4. For scheduling: `list_calendars()`, then `search_events(calendar_id, start, end)` to check availability
5. `create_event(calendar_id, title, start_time, end_time, participants)` to book the meeting

## Architecture

- Public MIT-licensed wrapper around Nylas v3 REST API
- Async HTTP via `httpx` with `Accept-Encoding: gzip` per Nylas docs recommendation
- pydantic v2 input validation
- Bearer token auth, server-side only
- Grant model strictly enforced (every request scoped by grant_id)
- Default grant_id fallback to env var for single-user agent setups

## Safety note

The `draft_reply` tool is the recommended primary path for AI-generated email content. LLMs are prone to hallucinating recipients or confidently writing incorrect bodies, and staging a draft for human review prevents bad sends. Use `send_message` only when the user has explicitly authorized auto-send for a specific workflow.

## Development

```bash
git clone https://github.com/NoBanks/nylas-mcp.git
cd nylas-mcp
pip install -e ".[dev]"
pytest
```

## License

MIT. See [LICENSE](LICENSE).

## Author

Ryan Hammer (NoBanks). Solo founder + engineer. Built this and 6 other MCP servers as part of a sprint to expose AI agent rails for the products and platforms shipping daily.

- GitHub: [@NoBanks](https://github.com/NoBanks)
- X/Twitter: [@livingagentic](https://x.com/livingagentic)
- Site: [livingagentic.me](https://livingagentic.me), [nohumannearby.com](https://nohumannearby.com)

Open to AI engineering roles, contract or full-time, remote-only.

#!/usr/bin/env python3
"""Smoke-test vault-mcp with the official MCP Python client."""

import asyncio
import importlib.metadata
import sys

from mcp import ClientSession
from mcp.client.stdio import StdioServerParameters, stdio_client


async def run(binary: str, vault: str) -> None:
    params = StdioServerParameters(command=binary, args=["--vault", vault])
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            init = await session.initialize()
            tools = await session.list_tools()
            names = [tool.name for tool in tools.tools]
            search = await session.call_tool("search_notes", {"query": "orchard"})
            backs = await session.call_tool("get_backlinks", {"note": "Home"})
            locked = await session.call_tool("read_note", {"note": "Locked"})
            orphans = await session.call_tool("find_orphans", {})
            lint = await session.call_tool("lint_vault", {})
            print("client mcp", importlib.metadata.version("mcp"))
            print("protocol", init.protocol_version)
            print("tools", ",".join(names))
            print("search", search.structured_content)
            print("backlinks", backs.structured_content)
            print("locked", locked.structured_content)
            print("find_orphans", orphans.structured_content)
            print("lint_vault", lint.structured_content)
            if "search_notes" not in names or "get_backlinks" not in names:
                raise SystemExit("missing tools")
            if search.is_error or backs.is_error or locked.is_error or orphans.is_error or lint.is_error:
                raise SystemExit("tool error")
            if locked.structured_content.get("locked") is not True:
                raise SystemExit("locked note was not marked locked")
            if "LOCKEDBODYSECRET" in str(locked):
                raise SystemExit("locked body leaked")
            if "Isolated.md" not in str(orphans.structured_content):
                raise SystemExit("find_orphans missed Isolated.md")
            lint_blob = str(lint.structured_content)
            if "ZLOCKEDLINK" in lint_blob or "LOCKEDLINKBODYSECRET" in lint_blob:
                raise SystemExit("locked note leaked through lint_vault")


def main() -> None:
    binary = sys.argv[1] if len(sys.argv) > 1 else "./vault-mcp"
    vault = sys.argv[2] if len(sys.argv) > 2 else "fixtures/edge_cases"
    asyncio.run(run(binary, vault))


if __name__ == "__main__":
    main()

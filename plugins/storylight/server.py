"""Local Codex stdio adapter. No network listener or model credentials."""
import json
import os
from pathlib import Path
import sys
import subprocess
from io import TextIOWrapper

config = Path(os.getenv("STORYLIGHT_CONFIG") or Path(os.environ["LOCALAPPDATA"])/"StorylightBeta/settings.json")
if not config.is_file():
    raise SystemExit("Run Setup.cmd from your Storylight checkout before enabling the plugin.")
settings = json.loads(config.read_text(encoding="utf8"))
STUDIO = Path(settings["code"])
PYTHON = Path(settings["python"])
# Portable manifests resolve a bare executable token. Relaunch in the trusted
# virtual environment so the host's Python needs no third-party dependencies.
if __name__ == "__main__" and Path(sys.executable).resolve() != PYTHON.resolve():
    if "--venv" in sys.argv:
        raise SystemExit("Storylight venv did not activate")
    raise SystemExit(subprocess.call([str(PYTHON), "-I", "-B", "-u", str(Path(__file__).resolve()), "--venv"], cwd=STUDIO))

import anyio
from mcp import types
from mcp.server.lowlevel import Server
from mcp.server.stdio import stdio_server


READ_ONLY = {"list_projects", "get_progress", "inspect_scene"}
server = Server("storylight", version="2.1.0-beta.3.1")


def engine():
    # Bind to the selected installation, independent of the chat's cwd.
    import engine_v2
    return engine_v2


@server.list_tools()
async def list_tools():
    return [
        types.Tool(
            name=name,
            description=schema["description"],
            inputSchema=schema["inputSchema"],
            annotations=types.ToolAnnotations(
                readOnlyHint=name in READ_ONLY,
                openWorldHint=False,
            ),
        )
        for name, schema in engine().SCHEMAS.items()
    ]


@server.call_tool()
async def call_tool(name, arguments):
    if name not in engine().SCHEMAS:
        raise ValueError("Unknown Storylight tool")
    data = await anyio.to_thread.run_sync(engine().dispatch, name, arguments)
    payload = data if isinstance(data, dict) else {"result": data}
    return types.CallToolResult(
        content=[types.TextContent(type="text", text=json.dumps(payload, ensure_ascii=False))],
        structuredContent=payload,
        isError=bool(payload.get("error")) or payload.get("ok") is False,
    )


async def serve():
    os.chdir(STUDIO)
    sys.path.insert(0, str(STUDIO))
    # Production scripts report progress using print(). Keep stdout JSON-RPC only.
    output = sys.stdout
    sys.stdout = sys.stderr
    # Import NumPy and other native modules before the Windows stdin reader starts.
    # The thread waiting on stdin can otherwise block native extension loading.
    engine()
    transport = anyio.wrap_file(TextIOWrapper(output.buffer, encoding="utf-8", newline="\n"))
    async with stdio_server(stdout=transport) as (read, write):
        await server.run(read, write, server.create_initialization_options())


if __name__ == "__main__":
    anyio.run(serve)

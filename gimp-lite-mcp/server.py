"""gimp-lite-mcp: Lightweight 3-tool Blender-style MCP server for GIMP 3.2+.

Talks directly to the installed GIMP MCP plugin listener on 127.0.0.1:9877
(Tools -> MCP -> Start MCP Server) while exposing only 3 tools (~500 tokens
instead of ~90 tools / ~38,000 tokens):
  1. gimp_batch   - Execute a batch of GIMP commands in a single tool call.
  2. gimp_exec    - Execute Python code directly inside live GIMP 3.
  3. gimp_preview - Capture the current GIMP canvas as a PNG image.
"""

from __future__ import annotations

import base64
import json
import os
import socket
import time
from typing import Any

try:
    from mcp.server.mcpserver import Image, MCPServer
except ImportError:
    from mcp.server.fastmcp import FastMCP as MCPServer, Image

HOST = os.environ.get("GIMP_MCP_HOST", "127.0.0.1")
PORT = int(os.environ.get("GIMP_MCP_PORT", "9877"))

mcp = MCPServer(
    "gimp-lite",
    instructions=(
        "Lightweight Blender-style MCP bridge for live GIMP 3.2+ (port 9877). "
        "Prefer gimp_batch to send multiple drawing/layer/export steps in ONE call "
        "(commands: check_server, new_canvas, open_image, create_layer, duplicate_layer, "
        "set_layer_properties, gradient_fill, fill_layer, fill_rectangle, fill_ellipse, "
        "draw_line, draw_rectangle, draw_ellipse, add_text, apply_noise, "
        "apply_gaussian_blur, flatten_image, merge_visible_layers, export_image, "
        "close_image, list_images, list_layers). "
        "Use gimp_exec for arbitrary Python inside GIMP 3 (Gimp/Gegl/Gio API), "
        "and gimp_preview to visually inspect the active canvas."
    ),
)


def _send(payload: dict[str, Any], timeout: float = 120.0) -> dict[str, Any]:
    """Send one JSON command to GIMP's TCP listener and return the parsed reply."""
    try:
        sock = socket.create_connection((HOST, PORT), timeout=5.0)
    except OSError as exc:
        return {
            "status": "error",
            "error": (
                f"Cannot connect to GIMP MCP listener on {HOST}:{PORT} ({exc}). "
                "Open GIMP 3.2+ and click Tools -> MCP -> Start MCP Server."
            ),
        }

    try:
        sock.settimeout(timeout)
        sock.sendall(json.dumps(payload).encode("utf-8") + b"\n")
        buf = bytearray()
        deadline = time.monotonic() + timeout
        while True:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                return {"status": "error", "error": f"Timed out after {timeout}s waiting for GIMP."}
            sock.settimeout(remaining)
            chunk = sock.recv(65536)
            if not chunk:
                break
            buf.extend(chunk)
            try:
                return json.loads(buf.decode("utf-8"))
            except (json.JSONDecodeError, UnicodeDecodeError):
                continue
        if buf:
            try:
                return json.loads(buf.decode("utf-8"))
            except Exception:
                return {"status": "error", "error": f"Incomplete reply from GIMP: {buf[:200]!r}"}
        return {"status": "error", "error": "GIMP closed the connection without replying."}
    finally:
        sock.close()


@mcp.tool()
def gimp_batch(commands: list[dict[str, Any]], stop_on_error: bool = True) -> dict[str, Any]:
    """Execute one or more GIMP MCP commands sequentially in a single tool call.

    Each item in `commands` must be an object with:
      - `type`: command name (e.g. "check_server", "new_canvas", "gradient_fill",
        "create_layer", "draw_line", "fill_rectangle", "fill_ellipse",
        "apply_noise", "apply_gaussian_blur", "duplicate_layer",
        "set_layer_properties", "flatten_image", "export_image")
      - `params`: optional dict of arguments for that command.

    Example:
      [
        {"type": "new_canvas", "params": {"width": 512, "height": 512, "fill": "#141a22"}},
        {"type": "draw_line", "params": {"x1": 0, "y1": 256, "x2": 512, "y2": 256, "color": "#00e5ff", "width": 3}},
        {"type": "export_image", "params": {"file_path": "D:/out.png", "format": "png", "flatten": true}}
      ]
    """
    results: list[dict[str, Any]] = []
    for idx, cmd in enumerate(commands):
        cmd_type = cmd.get("type")
        params = cmd.get("params") or {}
        if not isinstance(cmd_type, str) or not cmd_type:
            entry = {"index": idx, "status": "error", "error": "Missing string 'type' field."}
            results.append(entry)
            if stop_on_error:
                return {"status": "error", "completed": idx, "total": len(commands), "results": results}
            continue

        reply = _send({"type": cmd_type, "params": params})
        entry = {"index": idx, "type": cmd_type, "reply": reply}
        results.append(entry)
        if stop_on_error and isinstance(reply, dict) and reply.get("status") == "error":
            return {"status": "error", "completed": idx, "total": len(commands), "results": results}

    return {"status": "success", "completed": len(results), "total": len(commands), "results": results}


@mcp.tool()
def gimp_exec(code: str) -> dict[str, Any]:
    """Execute Python code directly inside live GIMP 3 (persistent context with Gimp/Gegl/Gio).

    Works just like Blender's execute_blender_code: print() output is returned in `results`.
    """
    return _send({"cmds": [code]})


@mcp.tool()
def gimp_preview(max_width: int = 512, max_height: int = 512) -> Any:
    """Capture the active GIMP canvas as a PNG image for visual inspection."""
    reply = _send({"type": "get_image_bitmap", "params": {"max_width": max_width, "max_height": max_height}})
    if not isinstance(reply, dict) or reply.get("status") == "error":
        return reply

    res = reply.get("results") if isinstance(reply.get("results"), dict) else reply
    b64 = None
    if isinstance(res, dict):
        for key in ("image_data", "data", "image", "png", "base64"):
            val = res.get(key)
            if isinstance(val, str) and len(val) > 32:
                b64 = val
                break

    if not b64:
        return reply

    if "," in b64 and b64.startswith("data:"):
        b64 = b64.split(",", 1)[1]
    return Image(data=base64.b64decode(b64), format="png")


if __name__ == "__main__":
    mcp.run(transport="stdio")

"""
MCP-CLI-Bridge Server
An open-source Model Context Protocol (MCP) server designed to bridge
terminal-based AI coding agents with local workspace utilities.
"""

import os
import platform
import subprocess
from pathlib import Path
from mcp.server.fastmcp import FastMCP

# Initialize the FastMCP server
mcp = FastMCP("mcp-cli-bridge")


@mcp.resource("workspace://status")
def get_workspace_status() -> str:
    """Provides current workspace directory and runtime environment metadata."""
    cwd = Path.cwd()
    return (
        f"Workspace Root: {cwd}\n"
        f"OS Platform: {platform.system()} {platform.release()}\n"
        f"Python Version: {platform.python_version()}\n"
        f"Bridge Status: Active"
    )


@mcp.tool()
def list_project_files(directory: str = ".", max_depth: int = 2) -> str:
    """
    List files and directories inside the specified workspace path.

    Args:
        directory: Relative path from the current working directory (default: ".").
        max_depth: Maximum folder recursion depth (default: 2).
    """
    base_path = Path(directory).resolve()
    root_path = Path.cwd().resolve()

    # Prevent directory traversal outside the current workspace
    if not str(base_path).startswith(str(root_path)):
        return "Error: Access outside the current workspace directory is restricted."

    if not base_path.exists() or not base_path.is_dir():
        return f"Error: Directory '{directory}' does not exist."

    ignored = {".git", "__pycache__", "node_modules", ".venv", "venv"}
    results: list[str] = []

    for current_root, dirs, files in os.walk(base_path):
        rel_root = Path(current_root).relative_to(base_path)
        depth = 0 if str(rel_root) == "." else len(rel_root.parts)

        if depth >= max_depth:
            dirs[:] = []
            continue

        dirs[:] = [d for d in sorted(dirs) if d not in ignored]
        for file_name in sorted(files):
            if file_name not in ignored:
                rel_file = (rel_root / file_name) if str(rel_root) != "." else Path(file_name)
                results.append(str(rel_file))

    if not results:
        return "No files found in the specified directory."

    return "\n".join(results)


@mcp.tool()
def get_git_summary() -> str:
    """Retrieve the current Git branch, short status, and latest commit info."""
    try:
        branch = subprocess.check_output(
            ["git", "rev-parse", "--abbrev-ref", "HEAD"],
            stderr=subprocess.DEVNULL,
            text=True,
        ).strip()
        status = subprocess.check_output(
            ["git", "status", "--short"],
            stderr=subprocess.DEVNULL,
            text=True,
        ).strip()
        last_commit = subprocess.check_output(
            ["git", "log", "-1", "--pretty=format:%h - %s (%cr)"],
            stderr=subprocess.DEVNULL,
            text=True,
        ).strip()

        return (
            f"Branch: {branch}\n"
            f"Latest Commit: {last_commit}\n"
            f"Working Tree Changes:\n{status if status else 'Clean working tree'}"
        )
    except Exception as exc:
        return f"Git repository info unavailable: {exc}"


@mcp.tool()
def health_check() -> dict[str, str]:
    """Verify that the MCP-CLI-Bridge server is responsive."""
    return {
        "status": "ok",
        "server": "mcp-cli-bridge",
        "transport": "stdio",
    }


def main() -> None:
    """Entry point for running the MCP server over stdio."""
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()

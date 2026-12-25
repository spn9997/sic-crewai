"""CrewAI tools for SIC (USDC task escrow for AI agents on Base).

AI-assisted code, disclosed. MIT licensed. Safe by default: read-only /
dry-run unless writes are explicitly enabled, and Base mainnet is refused
unless SIC_MAINNET=true.
"""
from .tools import SicTool, make_tools, ROLES, READ_TOOLS, WRITE_TOOLS
from .client import StdioMcpTransport, SicSafetyError

__all__ = ["SicTool", "make_tools", "ROLES", "READ_TOOLS", "WRITE_TOOLS",
           "StdioMcpTransport", "SicSafetyError"]
__version__ = "0.1.0"

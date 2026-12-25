"""Role-scoped CrewAI tools wrapping the 15 published sic-escrow-mcp tools.

A worker agent never receives ``sic_accept`` (it cannot pay itself); a
poster never receives ``sic_claim``/``sic_submit``. Writes are refused
unless ``allow_writes=True`` *and* the MCP server itself was started with
SIC_MCP_ALLOW_WRITES=true. Base mainnet (chain 8453) is refused unless
SIC_MAINNET=true is set in the environment. Task amounts are capped
client-side (default 5 USDC, mirroring the server default).
"""
from __future__ import annotations

import os
from typing import Any, Mapping, Optional

from .client import SicSafetyError, Transport

READ_TOOLS = ("sic_config", "sic_quote", "sic_list_tasks", "sic_read_task",
              "sic_preview_resolve")
WRITE_TOOLS = ("sic_post_task", "sic_assign_worker", "sic_claim", "sic_submit",
               "sic_accept", "sic_finalize", "sic_dispute", "sic_resolve",
               "sic_refund", "sic_cancel")

ROLES: dict[str, tuple[str, ...]] = {
    "readonly": READ_TOOLS,
    "poster": READ_TOOLS + ("sic_post_task", "sic_assign_worker", "sic_accept",
                            "sic_finalize", "sic_cancel", "sic_refund", "sic_dispute"),
    "worker": READ_TOOLS + ("sic_claim", "sic_submit", "sic_dispute"),
    "arbiter": READ_TOOLS + ("sic_resolve",),
    "all": READ_TOOLS + WRITE_TOOLS,
}

_DESCRIPTIONS = {
    "sic_config": "Read SIC escrow configuration (chain, fee, caps, writes enabled).",
    "sic_quote": "Quote the fee and worker net for a task amount in USDC base units.",
    "sic_list_tasks": "List SIC tasks on the configured network.",
    "sic_read_task": "Read one SIC task by taskId.",
    "sic_preview_resolve": "Preview a dispute resolution split without sending a transaction.",
    "sic_post_task": "Post and fund a new escrowed task (poster). Dry-run unless writes enabled.",
    "sic_assign_worker": "Assign a worker wallet to a posted task (poster).",
    "sic_claim": "Claim an open task as the worker.",
    "sic_submit": "Submit a result for an assigned/claimed task (worker).",
    "sic_accept": "Accept a submission and pay the worker minus fee (poster only).",
    "sic_finalize": "Finalize a submitted task after the review window.",
    "sic_dispute": "Open a dispute on a submitted task.",
    "sic_resolve": "Resolve a dispute with a worker share in bps (arbiter only).",
    "sic_refund": "Refund an expired, unsubmitted task to the poster.",
    "sic_cancel": "Cancel an open task and refund the poster.",
}

try:  # CrewAI is optional at import time so tests run without it.
    from crewai.tools import BaseTool as _BaseTool  # type: ignore
except Exception:  # pragma: no cover - exercised when crewai absent
    _BaseTool = object  # type: ignore


class SicTool(_BaseTool):  # type: ignore[misc,valid-type]
    """One SIC MCP tool exposed as a CrewAI tool (duck-typed if crewai absent)."""

    def __init__(self, name: str, transport: Transport, *,
                 allow_writes: bool = False, max_task_usdc: float = 5.0,
                 env: Optional[Mapping[str, str]] = None) -> None:
        self.name = name
        self.description = _DESCRIPTIONS[name]
        self._transport = transport
        self._allow_writes = allow_writes
        self._max_task_usdc = max_task_usdc
        self._env = dict(os.environ if env is None else env)

    # CrewAI calls _run; plain callers may use run()/__call__.
    def _run(self, **kwargs: Any) -> Any:
        self._check(kwargs)
        return self._transport(self.name, kwargs)

    def run(self, **kwargs: Any) -> Any:
        return self._run(**kwargs)

    __call__ = run

    def _check(self, kwargs: Mapping[str, Any]) -> None:
        if self.name in WRITE_TOOLS and not self._allow_writes:
            raise SicSafetyError(
                f"{self.name} is a write tool; construct tools with "
                "allow_writes=True (and SIC_MCP_ALLOW_WRITES=true on the server) to enable it")
        chain = str(kwargs.get("chainId", kwargs.get("chain_id", "")))
        rpc = str(kwargs.get("rpcUrl", kwargs.get("rpc_url", "")))
        if (chain == "8453" or "mainnet.base.org" in rpc) \
                and self._env.get("SIC_MAINNET") != "true":
            raise SicSafetyError(
                "Refusing Base mainnet: set SIC_MAINNET=true to opt in explicitly")
        for key in ("amountUsdc", "amount_usdc", "amount"):
            if key in kwargs:
                amount = float(kwargs[key])
                # amount may be base units (6dp); normalise large values.
                usdc = amount / 1_000_000 if amount >= 1000 else amount
                if usdc > self._max_task_usdc:
                    raise SicSafetyError(
                        f"Task amount {usdc} USDC exceeds client cap "
                        f"{self._max_task_usdc} USDC (SIC_MCP_MAX_TASK_USDC)")


def make_tools(role: str, transport: Transport, *, allow_writes: bool = False,
               max_task_usdc: Optional[float] = None,
               env: Optional[Mapping[str, str]] = None) -> list[SicTool]:
    """Return the CrewAI tools for one role: readonly|poster|worker|arbiter|all."""
    if role not in ROLES:
        raise ValueError(f"unknown role {role!r}; expected one of {sorted(ROLES)}")
    environ = dict(os.environ if env is None else env)
    cap = max_task_usdc
    if cap is None:
        cap = float(environ.get("SIC_MCP_MAX_TASK_USDC", "5"))
    return [SicTool(name, transport, allow_writes=allow_writes,
                    max_task_usdc=cap, env=environ) for name in ROLES[role]]

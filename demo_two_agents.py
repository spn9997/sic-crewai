#!/usr/bin/env python3
"""Two-agent SIC demo through CrewAI-role toolsets + sic-escrow-mcp.

Local Anvil only. Poster (Anvil #3, funded by upstream DeployLocal) posts a
5 USDC task, worker (Anvil #4) claims and submits, poster accepts; worker
must receive 4.975 USDC and treasury 0.025 USDC (0.50% fee). Each role runs
its own `npx -y sic-escrow-mcp@0.1.1` process with its own key via env.
Public Anvil test keys only; refuses any chain other than 31337/1337.
"""
from __future__ import annotations

import json
import os
import sys
import urllib.request

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))
from sic_crewai import StdioMcpTransport, make_tools  # noqa: E402

RPC = os.environ.get("SIC_RPC_URL", "http://127.0.0.1:18545")
ESCROW = os.environ["SIC_ESCROW_ADDRESS"]
USDC = os.environ["SIC_USDC_ADDRESS"]
POSTER = "0x90F79bf6EB2c4f870365E785982E1f101E93b906"
WORKER = "0x15d34AAf54267DB7D7c367839AAf71A00a2C6A65"
TREASURY = "0x70997970C51812dc3A010C7d01b50e0d17dc79C8"
# Public Anvil development keys (Foundry book); local chain only, no value.
POSTER_KEY = "0x7c852118294e51e653712a81e05800f419141751be58f605c371e15141b007a6"
WORKER_KEY = "0x47e179ec197488593b187f80a00eb0da91f1b9d0b13f8733639f19c30a34926a"
AMOUNT = 5_000_000          # 5 USDC, 6 decimals
FEE = 25_000                # 0.025 USDC (50 bps)
NET = AMOUNT - FEE          # 4.975 USDC


def rpc(method, params):
    req = urllib.request.Request(
        RPC, data=json.dumps({"jsonrpc": "2.0", "id": 1,
                              "method": method, "params": params}).encode(),
        headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=10) as r:
        out = json.loads(r.read())
    if "error" in out:
        raise RuntimeError(f"RPC {method}: {out['error']}")
    return out["result"]


def balance(addr: str) -> int:
    data = "0x70a08231" + addr[2:].lower().rjust(64, "0")  # balanceOf(address)
    return int(rpc("eth_call", [{"to": USDC, "data": data}, "latest"]), 16)


def unwrap(result):
    """MCP tools/call result -> parsed JSON payload; raise on tool error."""
    if isinstance(result, dict) and result.get("isError"):
        raise RuntimeError(result["content"][0]["text"])
    text = result["content"][0]["text"]
    return json.loads(text)


def fmt(base: int) -> str:
    return f"{base / 1e6:.6f}"


def main() -> int:
    chain = int(rpc("eth_chainId", []), 16)
    if chain not in (31337, 1337):
        raise SystemExit(f"Refusing chain {chain}: local Anvil only (public test keys).")
    print(f"sic-crewai demo: chain {chain} (anvil), escrow {ESCROW}, usdc {USDC}")
    print(f"poster {POSTER}\nworker {WORKER}\ntreasury {TREASURY}")

    def env(key):
        return {"SIC_RPC_URL": RPC, "SIC_ESCROW_ADDRESS": ESCROW,
                "SIC_USDC_ADDRESS": USDC, "SIC_PRIVATE_KEY": key,
                "SIC_MCP_ALLOW_WRITES": "true", "SIC_MCP_MAX_TASK_USDC": "5"}

    cmd = ["npx", "-y", "sic-escrow-mcp@0.1.1"]
    with StdioMcpTransport(cmd, env(POSTER_KEY)) as pt, \
            StdioMcpTransport(cmd, env(WORKER_KEY)) as wt:
        poster = {t.name: t for t in make_tools("poster", pt, allow_writes=True)}
        worker = {t.name: t for t in make_tools("worker", wt, allow_writes=True)}
        assert "sic_accept" not in worker and "sic_claim" not in poster
        print("role-scoping ok: worker has no sic_accept, poster has no sic_claim/sic_submit")

        before = {a: balance(a) for a in (POSTER, WORKER, TREASURY, ESCROW)}
        print("balances before:", {k: fmt(v) for k, v in before.items()})

        quote = unwrap(poster["sic_quote"].run(amountUsdc="5"))
        print(f"quote: amount {quote['amountUsdc']} fee {quote['feeUsdc']} "
              f"workerNet {quote['workerNetUsdc']}")
        assert int(quote["fee"]) == FEE and int(quote["workerNet"]) == NET

        posted = unwrap(poster["sic_post_task"].run(
            amountUsdc="5", inSeconds="86400",
            spec="Write a two-sentence status report on the SIC escrow."))
        task_id = str(posted["taskId"])
        print(f"1. poster posts task {task_id} tx {posted['tx']}")

        claimed = unwrap(worker["sic_claim"].run(taskId=task_id))
        print(f"2. worker claims task {task_id} tx {claimed['tx']} status {claimed['status']}")

        submitted = unwrap(worker["sic_submit"].run(
            taskId=task_id,
            result="SIC locks USDC until the poster accepts the result. "
                   "On acceptance the worker is paid minus a 0.50% fee."))
        print(f"3. worker submits tx {submitted['tx']} status {submitted['status']}")

        accepted = unwrap(poster["sic_accept"].run(taskId=task_id))
        print(f"4. poster accepts tx {accepted['tx']} status {accepted['status']}")

        task = unwrap(poster["sic_read_task"].run(taskId=task_id))
        print(f"task {task_id} statusName {task['statusName']} amountUsdc {task['amountUsdc']}")
        assert task["statusName"] == "Accepted", task

    after = {a: balance(a) for a in (POSTER, WORKER, TREASURY, ESCROW)}
    print("balances after:", {k: fmt(v) for k, v in after.items()})
    checks = {
        "poster -5.000000": after[POSTER] - before[POSTER] == -AMOUNT,
        "worker +4.975000": after[WORKER] - before[WORKER] == NET,
        "treasury +0.025000": after[TREASURY] - before[TREASURY] == FEE,
        "escrow unchanged": after[ESCROW] == before[ESCROW],
    }
    for name, ok in checks.items():
        print(f"check {name}: {'PASS' if ok else 'FAIL'}")
    if not all(checks.values()):
        print("DEMO FAILED", file=sys.stderr)
        return 1
    print("DEMO PASSED: worker paid 4.975 USDC, treasury fee 0.025 USDC")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""
Decentralized Shared Expense Vault — Demo Script
=================================================
Runs automatically against 3 live nodes (5000, 5001, 5002).
Simulates a group of 3 friends (Alice, Bob, Charlie) sharing
expenses for a trip.

Usage:
  1. Start node1, node2, node3 in separate terminals first.
  2. python demo.py
"""

import requests
import json
import time
import sys

NODES = [
    "http://localhost:5000",
    "http://localhost:5001",
    "http://localhost:5002",
]

SEPARATOR = "=" * 70


def wait_for_nodes():
    print(f"\n{SEPARATOR}")
    print("  Waiting for all nodes to be ready...")
    print(SEPARATOR)
    for node in NODES:
        for attempt in range(20):
            try:
                r = requests.get(f"{node}/status", timeout=3)
                if r.status_code == 200:
                    d = r.json()
                    print(f"  ✓  {node}  (chain length: {d['chain_length']})")
                    break
            except Exception:
                pass
            time.sleep(1)
            if attempt == 19:
                print(f"  ✗  {node} is NOT responding. Please start it first.")
                sys.exit(1)


def post(node, path, data=None):
    url = f"{node}{path}"
    r = requests.post(url, json=data, timeout=10)
    print(f"  POST {url}  →  {r.status_code}")
    resp = r.json()
    if "error" in resp:
        print(f"       ERROR: {resp['error']}")
    return resp


def get(node, path):
    url = f"{node}{path}"
    r = requests.get(url, timeout=10)
    return r.json()


def print_step(n, title):
    print(f"\n{SEPARATOR}")
    print(f"  STEP {n}: {title}")
    print(SEPARATOR)


def print_balances(node):
    data = get(node, "/balances")
    print(f"\n  Balance sheet @ {node}:")
    for member, bal in data["balances"].items():
        arrow = "+" if bal >= 0 else ""
        print(f"      {member:<12}  {arrow}{bal:.2f}  INR")


def print_chain_summary(node):
    data = get(node, "/chain")
    print(f"\n  Chain @ {node}   ({data['length']} blocks)")
    for block in data["chain"]:
        txn_count = len(block["transactions"])
        print(f"    Block #{block['index']:>2}  |  hash: {block['hash'][:20]}…  |  "
              f"txns: {txn_count}  |  mined_by: {block.get('mined_by','system')}")


def assert_chains_identical():
    chains = []
    for node in NODES:
        data = get(node, "/chain")
        chains.append(data["chain"])
    # Compare lengths
    lengths = [len(c) for c in chains]
    if len(set(lengths)) != 1:
        print(f"\n  ✗  CHAIN LENGTHS DIFFER: {lengths}")
        return False
    # Compare last block hashes
    hashes = [c[-1]["hash"] for c in chains]
    if len(set(hashes)) != 1:
        print(f"\n  ✗  LAST BLOCK HASHES DIFFER: {hashes}")
        return False
    # Deep compare full chain
    ref = json.dumps(chains[0], sort_keys=True)
    for i, chain in enumerate(chains[1:], 1):
        if json.dumps(chain, sort_keys=True) != ref:
            print(f"\n  ✗  NODE {i+1} CHAIN DIFFERS from node 1!")
            return False
    return True


# ══════════════════════════════ MAIN DEMO ════════════════════════════════════

def main():
    print(f"\n{'#'*70}")
    print(f"#   Decentralized Shared Expense Vault — Live Demo")
    print(f"#   3 friends, 1 trip, 0 trust issues.")
    print(f"{'#'*70}")

    wait_for_nodes()

    # ─── STEP 1: Register peers ───────────────────────────────────────────────
    print_step(1, "Register all nodes as peers of each other")
    for i, node in enumerate(NODES):
        peers = [n for n in NODES if n != node]
        post(node, "/nodes/register", {"nodes": peers})
        print(f"    {node} now knows peers: {peers}")

    time.sleep(0.5)

    # ─── STEP 2: Deposits from Node 1 ────────────────────────────────────────
    print_step(2, "Deposits — each member puts money into the vault (via Node 5000)")
    deposits = [
        {"type": "deposit", "member": "Alice", "amount": 5000},
        {"type": "deposit", "member": "Bob",   "amount": 3000},
        {"type": "deposit", "member": "Charlie","amount": 4000},
    ]
    for d in deposits:
        post(NODES[0], "/transactions/new", d)
        print(f"      {d['member']} deposited ₹{d['amount']}")

    # ─── STEP 3: Mine Block 1 on Node 1 ──────────────────────────────────────
    print_step(3, "Mine Block #1 on Node 5000 → auto-broadcast to 5001 & 5002")
    result = post(NODES[0], "/mine")
    print(f"    Mined: {result.get('message')}")
    print(f"    Hash : {result.get('block', {}).get('hash', '')[:32]}…")
    time.sleep(1)

    # ─── STEP 4: Add Expense from Node 2 ─────────────────────────────────────
    print_step(4, "Add Expense — Group Dinner (paid by Alice, split equally) via Node 5001")
    expense1 = {
        "type": "add_expense",
        "description": "Group Dinner at Hotel Saravana Bhavan",
        "total_amount": 1200,
        "paid_by": "Alice",
        "split_among": ["Alice", "Bob", "Charlie"],
        "split_type": "equal",
    }
    post(NODES[1], "/transactions/new", expense1)
    print(f"      ₹1200 dinner — each owes ₹400")

    # ─── STEP 5: Add Expense from Node 3 ─────────────────────────────────────
    print_step(5, "Add Expense — Hotel Stay (paid by Bob, custom split) via Node 5002")
    expense2 = {
        "type": "add_expense",
        "description": "Hotel Stay — 2 nights",
        "total_amount": 3000,
        "paid_by": "Bob",
        "split_among": ["Alice", "Bob", "Charlie"],
        "split_type": "custom",
        "custom_shares": {
            "Alice": 1000,    # Alice gets a single room
            "Bob": 1000,      # Bob gets a single room
            "Charlie": 1000,  # Charlie gets a single room
        },
    }
    post(NODES[2], "/transactions/new", expense2)
    print(f"      ₹3000 hotel — ₹1000 each")

    # ─── STEP 6: Mine Block 2 on Node 2 ──────────────────────────────────────
    print_step(6, "Mine Block #2 on Node 5001 (has dinner expense) → broadcast")
    result = post(NODES[1], "/mine")
    print(f"    Mined: {result.get('message')}")
    time.sleep(1)

    # ─── STEP 7: Mine Block 3 on Node 3 ──────────────────────────────────────
    print_step(7, "Mine Block #3 on Node 5002 (has hotel expense) → broadcast")
    result = post(NODES[2], "/mine")
    print(f"    Mined: {result.get('message')}")
    time.sleep(1)

    # ─── STEP 8: Settle dues from Node 1 ─────────────────────────────────────
    print_step(8, "Settle Dues — Charlie pays Alice what he owes (via Node 5000)")
    print_balances(NODES[0])
    settle1 = {
        "type": "settle",
        "from_member": "Charlie",
        "to_member": "Alice",
        "amount": 400,   # Charlie's share of dinner
    }
    post(NODES[0], "/transactions/new", settle1)
    print(f"\n      Charlie → Alice: ₹400 (dinner share)")

    settle2 = {
        "type": "settle",
        "from_member": "Alice",
        "to_member": "Bob",
        "amount": 1000,  # Alice's share of hotel
    }
    post(NODES[0], "/transactions/new", settle2)
    print(f"      Alice → Bob: ₹1000 (hotel share)")

    # ─── STEP 9: Mine Block 4 on Node 1 ──────────────────────────────────────
    print_step(9, "Mine Block #4 on Node 5000 (settlements) → broadcast to all")
    result = post(NODES[0], "/mine")
    print(f"    Mined: {result.get('message')}")
    time.sleep(1)

    # ─── STEP 10: Force consensus on all nodes ────────────────────────────────
    print_step(10, "Force consensus resolution on all nodes")
    for node in NODES:
        r = get(node, "/nodes/resolve")
        print(f"    {node}: {r['message']}")

    time.sleep(0.5)

    # ─── STEP 11: Show final chain on all nodes ───────────────────────────────
    print_step(11, "Final Blockchain State — ALL NODES")
    for node in NODES:
        print_chain_summary(node)

    # ─── STEP 12: Show balances on all nodes ─────────────────────────────────
    print_step(12, "Final Balance Sheet — ALL NODES")
    for node in NODES:
        print_balances(node)

    # ─── STEP 13: Verify chain consistency ───────────────────────────────────
    print_step(13, "Chain Consistency Check")
    if assert_chains_identical():
        print("\n  ✅  SUCCESS — All 3 nodes have IDENTICAL blockchain data!")
        print("      The ledger is tamper-proof and decentralized.\n")
    else:
        print("\n  ❌  FAILURE — Chains are NOT identical. Check node logs.\n")

    print(f"\n{'#'*70}")
    print(f"#   Demo Complete!")
    print(f"{'#'*70}\n")


if __name__ == "__main__":
    main()

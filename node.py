"""
Decentralized Shared Expense Vault — Blockchain Node
=====================================================
Run as:  python node.py --port 5000
Each node stores its chain in chain_<port>.json and talks to peers via HTTP.
"""

import hashlib
import json
import time
import sys
import os
import argparse
import requests
from datetime import datetime
from urllib.parse import urlparse
from flask import Flask, jsonify, request, render_template_string

# ─────────────────────────────── Dashboard UI ────────────────────────────────

DASHBOARD_HTML = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Expense Vault Node {{ port }}</title>
    <link href="https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;600&family=JetBrains+Mono&display=swap" rel="stylesheet">
    <style>
        :root {
            --bg: #0f172a;
            --card: #1e293b;
            --accent: #38bdf8;
            --text: #f8fafc;
            --dim: #94a3b8;
            --success: #22c55e;
            --warning: #f59e0b;
        }
        * { box-sizing: border-box; }
        body { 
            font-family: 'Outfit', sans-serif; 
            background: var(--bg); 
            color: var(--text); 
            margin: 0; 
            padding: 20px;
            display: grid;
            grid-template-columns: 350px 1fr;
            gap: 20px;
            height: 100vh;
        }
        h1, h2, h3 { margin: 0; }
        .sidebar { display: flex; flex-direction: column; gap: 20px; overflow-y: auto; }
        .main { display: flex; flex-direction: column; gap: 20px; overflow-y: auto; padding-right: 10px; }
        .card { 
            background: var(--card); 
            border-radius: 12px; 
            padding: 20px; 
            border: 1px solid rgba(255,255,255,0.05);
            box-shadow: 0 4px 6px -1px rgb(0 0 0 / 0.1);
        }
        .accent-text { color: var(--accent); font-weight: 600; }
        .mono { font-family: 'JetBrains Mono', monospace; font-size: 0.85em; }
        
        .status-badge {
            display: inline-block;
            padding: 4px 12px;
            border-radius: 20px;
            font-size: 0.8em;
            background: rgba(34, 197, 94, 0.1);
            color: var(--success);
            border: 1px solid rgba(34, 197, 94, 0.2);
        }

        .balance-item {
            display: flex;
            justify-content: space-between;
            padding: 10px 0;
            border-bottom: 1px solid rgba(255,255,255,0.05);
        }
        .balance-val { font-weight: 600; }
        .positive { color: var(--success); }
        .negative { color: var(--warning); }

        .block-card {
            margin-bottom: 15px;
            transition: transform 0.2s;
        }
        .block-card:hover { transform: translateY(-2px); border-color: var(--accent); }
        .block-header {
            display: flex;
            justify-content: space-between;
            margin-bottom: 10px;
            border-bottom: 1px solid rgba(255,255,255,0.1);
            padding-bottom: 5px;
        }
        .txn-list { list-style: none; padding: 0; margin: 0; font-size: 0.9em; }
        .txn-item {
            padding: 8px;
            background: rgba(0,0,0,0.2);
            margin-bottom: 5px;
            border-radius: 6px;
        }

        button {
            background: var(--accent);
            color: var(--bg);
            border: none;
            padding: 10px 15px;
            border-radius: 8px;
            font-weight: 600;
            cursor: pointer;
            transition: opacity 0.2s;
        }
        button:hover { opacity: 0.9; }

        .pending-tag {
            background: var(--warning);
            color: black;
            font-size: 0.7em;
            padding: 2px 6px;
            border-radius: 4px;
            margin-left: 8px;
        }

        ::-webkit-scrollbar { width: 6px; }
        ::-webkit-scrollbar-track { background: transparent; }
        ::-webkit-scrollbar-thumb { background: rgba(255,255,255,0.1); border-radius: 10px; }
    </style>
</head>
<body>

    <div class="sidebar">
        <div class="card">
            <h2 style="font-size: 1.2em; margin-bottom: 5px;">Node <span class="accent-text">:{{ port }}</span></h2>
            <div class="status-badge">● Online</div>
            <p style="font-size: 0.9em; color: var(--dim); margin-top: 15px;">
                Decentralized Shared Expense Vault Ledger
            </p>
        </div>

        <div class="card">
            <h3 style="margin-bottom: 15px; font-size: 1em; display: flex; justify-content: space-between;">
                Balances <span>₹</span>
            </h3>
            <div id="balances">Loading...</div>
        </div>

        <div class="card">
            <h3 style="margin-bottom: 15px; font-size: 1em;">Network Peers</h3>
            <ul id="peers" class="mono" style="list-style: none; padding: 0; color: var(--dim); font-size: 0.8em;"></ul>
        </div>
    </div>

    <div class="main">
        <div style="display: flex; justify-content: space-between; align-items: center;">
            <h2 style="font-size: 1.5em;"><span class="accent-text">Blockchain</span> Explorer</h2>
            <div style="display: flex; gap: 10px;">
                <button onclick="mineNode()">Mine Block</button>
                <button onclick="resolveConflicts()" style="background: transparent; border: 1px solid var(--accent); color: var(--accent);">Sync Chain</button>
            </div>
        </div>

        <div id="chain"></div>
    </div>

    <script>
        async function fetchData() {
            try {
                // Chain
                const chainRes = await fetch('/chain');
                const chainData = await chainRes.json();
                renderChain(chainData.chain);

                // Balances
                const balRes = await fetch('/balances');
                const balData = await balRes.json();
                renderBalances(balData.balances);

                // Status/Peers
                const statusRes = await fetch('/status');
                const statusData = await statusRes.json();
                renderPeers(statusData.peers);

            } catch (e) { console.error("Update failed", e); }
        }

        function renderBalances(balances) {
            const container = document.getElementById('balances');
            container.innerHTML = '';
            for (const [user, val] of Object.entries(balances)) {
                const cls = val >= 0 ? 'positive' : 'negative';
                const sign = val >= 0 ? '+' : '';
                container.innerHTML += `
                    <div class="balance-item">
                        <span>${user}</span>
                        <span class="balance-val ${cls}">${sign}${val.toFixed(2)}</span>
                    </div>
                `;
            }
        }

        function renderPeers(peers) {
            const list = document.getElementById('peers');
            list.innerHTML = peers.map(p => `<li>● ${p}</li>`).join('') || 'None';
        }

        function renderChain(chain) {
            const container = document.getElementById('chain');
            container.innerHTML = chain.reverse().map(block => `
                <div class="card block-card">
                    <div class="block-header">
                        <span class="accent-text">BLOCK #${block.index}</span>
                        <span class="mono" style="color: var(--dim); font-size: 0.7em;">${block.hash}</span>
                    </div>
                    <div style="font-size: 0.85em; margin-bottom: 10px; color: var(--dim);">
                        Proof: ${block.proof} • Mined by: ${block.mined_by}
                    </div>
                    <div>
                        <ul class="txn-list">
                            ${block.transactions.map(tx => `
                                <li class="txn-item">
                                    <div style="display: flex; justify-content: space-between;">
                                        <b style="color: var(--accent);">${tx.type.toUpperCase()}</b>
                                        <span class="mono">₹${tx.amount || tx.total_amount}</span>
                                    </div>
                                    <div style="font-size: 0.85em; margin-top: 4px;">
                                        ${tx.member ? `Member: ${tx.member}` : ``}
                                        ${tx.paid_by ? `Paid by: ${tx.paid_by}` : ``}
                                        ${tx.from_member ? `${tx.from_member} → ${tx.to_member}` : ``}
                                    </div>
                                </li>
                            `).join('') || '<li style="opacity: 0.5;">No transactions in this block</li>'}
                        </ul>
                    </div>
                </div>
            `).join('');
        }

        async function mineNode() {
            const res = await fetch('/mine', { method: 'POST' });
            const data = await res.json();
            alert(data.message);
            fetchData();
        }

        async function resolveConflicts() {
            const res = await fetch('/nodes/resolve');
            const data = await res.json();
            alert(data.message);
            fetchData();
        }

        // Live update
        setInterval(fetchData, 3000);
        fetchData();
    </script>
</body>
</html>
"""

# ─────────────────────────────── helpers ────────────────────────────────────

def sha256(data: str) -> str:
    return hashlib.sha256(data.encode()).hexdigest()


def block_hash(block: dict) -> str:
    """Deterministic SHA-256 of a block dict (excluding 'hash' field)."""
    b = {k: v for k, v in block.items() if k != "hash"}
    raw = json.dumps(b, sort_keys=True)
    return sha256(raw)


# ─────────────────────────────── Blockchain ──────────────────────────────────

class Blockchain:
    DIFFICULTY = "0000"   # PoW target: hash must start with this

    def __init__(self, port: int):
        self.port = port
        self.chain: list[dict] = []
        self.pending_transactions: list[dict] = []
        self.peers: set[str] = set()
        self.chain_file = f"chain_{port}.json"

        if os.path.exists(self.chain_file):
            self._load_chain()
        else:
            self._create_genesis_block()

    # ── persistence ──────────────────────────────────────────────────────────

    def _save_chain(self):
        with open(self.chain_file, "w") as f:
            json.dump(self.chain, f, indent=2)

    def _load_chain(self):
        with open(self.chain_file) as f:
            self.chain = json.load(f)
        print(f"[Node {self.port}] Loaded existing chain ({len(self.chain)} blocks)")

    # ── genesis ───────────────────────────────────────────────────────────────

    def _create_genesis_block(self):
        genesis = {
            "index": 0,
            "timestamp": "2026-02-23T00:00:00",
            "transactions": [],
            "proof": 0,
            "previous_hash": "0" * 64,
            "mined_by": "system",
            "hash": "",
        }
        genesis["hash"] = block_hash(genesis)
        self.chain.append(genesis)
        self._save_chain()
        print(f"[Node {self.port}] Genesis block created → {genesis['hash'][:16]}…")

    # ── proof of work ─────────────────────────────────────────────────────────

    def proof_of_work(self, last_proof: int, last_hash: str) -> int:
        """Find nonce where sha256(last_proof|nonce|last_hash) starts with DIFFICULTY."""
        nonce = 0
        while True:
            guess = sha256(f"{last_proof}{nonce}{last_hash}")
            if guess.startswith(self.DIFFICULTY):
                return nonce
            nonce += 1

    # ── transactions ──────────────────────────────────────────────────────────

    def add_transaction(self, tx: dict) -> dict:
        """Validate and add a transaction to the mempool. Returns error dict or None."""
        required = {
            "deposit": ["type", "member", "amount"],
            "add_expense": ["type", "description", "total_amount", "paid_by",
                            "split_among", "split_type"],
            "settle": ["type", "from_member", "to_member", "amount"],
        }
        tx_type = tx.get("type")
        if tx_type not in required:
            return {"error": f"Unknown transaction type '{tx_type}'"}
        for field in required[tx_type]:
            if field not in tx:
                return {"error": f"Missing field '{field}' in {tx_type} transaction"}
        if tx_type in ("deposit", "settle") and tx["amount"] <= 0:
            return {"error": "Amount must be positive"}
        if tx_type == "add_expense":
            if tx["total_amount"] <= 0:
                return {"error": "total_amount must be positive"}
            if tx["split_type"] not in ("equal", "custom"):
                return {"error": "split_type must be 'equal' or 'custom'"}
            if tx["split_type"] == "custom":
                shares = tx.get("custom_shares", {})
                if abs(sum(shares.values()) - tx["total_amount"]) > 0.01:
                    return {"error": "custom_shares must sum to total_amount"}
        tx["timestamp"] = datetime.utcnow().isoformat()
        self.pending_transactions.append(tx)
        return None

    # ── mining ────────────────────────────────────────────────────────────────

    def mine_block(self, miner_node: str) -> dict:
        last = self.chain[-1]
        proof = self.proof_of_work(last["proof"], last["hash"])
        block = {
            "index": len(self.chain),
            "timestamp": datetime.utcnow().isoformat(),
            "transactions": list(self.pending_transactions),
            "proof": proof,
            "previous_hash": last["hash"],
            "mined_by": miner_node,
            "hash": "",
        }
        block["hash"] = block_hash(block)
        self.chain.append(block)
        self.pending_transactions.clear()
        self._save_chain()
        return block

    # ── validation ────────────────────────────────────────────────────────────

    def is_chain_valid(self, chain: list[dict]) -> bool:
        for i in range(1, len(chain)):
            prev = chain[i - 1]
            curr = chain[i]
            # check linkage
            if curr["previous_hash"] != prev["hash"]:
                return False
            # recompute hash
            if block_hash(curr) != curr["hash"]:
                return False
            # check PoW
            guess = sha256(f"{prev['proof']}{curr['proof']}{prev['hash']}")
            if not guess.startswith(self.DIFFICULTY):
                return False
        return True

    # ── consensus (longest valid chain) ──────────────────────────────────────

    def resolve_conflicts(self) -> bool:
        """Replace our chain with the longest valid chain among peers."""
        best_chain = None
        best_len = len(self.chain)
        for peer in self.peers:
            try:
                r = requests.get(f"{peer}/chain", timeout=5)
                if r.status_code == 200:
                    data = r.json()
                    peer_chain = data["chain"]
                    if len(peer_chain) > best_len and self.is_chain_valid(peer_chain):
                        best_len = len(peer_chain)
                        best_chain = peer_chain
            except Exception as e:
                print(f"[Node {self.port}] Could not reach peer {peer}: {e}")
        if best_chain:
            self.chain = best_chain
            self._save_chain()
            return True
        return False

    # ── broadcast ─────────────────────────────────────────────────────────────

    def broadcast_block(self, block: dict):
        for peer in self.peers:
            try:
                requests.post(f"{peer}/nodes/broadcast_block",
                              json={"block": block}, timeout=5)
                print(f"[Node {self.port}] Broadcast block #{block['index']} → {peer}")
            except Exception as e:
                print(f"[Node {self.port}] Broadcast failed to {peer}: {e}")

    def accept_broadcast_block(self, block: dict) -> dict:
        """
        Try to append a block received from a peer.
        Returns {"status": "accepted"|"rejected"|"resynced", ...}
        """
        last = self.chain[-1]
        # Check if block directly extends our chain
        if (block["previous_hash"] == last["hash"]
                and block["index"] == last["index"] + 1
                and block_hash(block) == block["hash"]
                and block_hash(block).startswith(self.DIFFICULTY) is False):

            # Validate PoW properly
            guess = sha256(f"{last['proof']}{block['proof']}{last['hash']}")
            if not guess.startswith(self.DIFFICULTY):
                return {"status": "rejected", "reason": "invalid proof-of-work"}

            self.chain.append(block)
            self._save_chain()
            return {"status": "accepted", "index": block["index"]}

        # Might be a fork — try consensus
        replaced = self.resolve_conflicts()
        if replaced:
            return {"status": "resynced", "chain_length": len(self.chain)}
        return {"status": "rejected",
                "reason": "block does not extend our chain and no longer peer chain found"}

    # ── balances ──────────────────────────────────────────────────────────────

    def get_balances(self) -> dict:
        """
        Replay all transactions to produce a balance sheet.
        Positive balance = amount owed TO this member.
        Negative balance = amount this member owes others.
        """
        balances: dict[str, float] = {}

        def ensure(member):
            if member not in balances:
                balances[member] = 0.0

        for block in self.chain:
            for tx in block.get("transactions", []):
                t = tx["type"]
                if t == "deposit":
                    ensure(tx["member"])
                    balances[tx["member"]] += tx["amount"]

                elif t == "add_expense":
                    paid_by = tx["paid_by"]
                    total = tx["total_amount"]
                    split_among = tx["split_among"]
                    ensure(paid_by)

                    if tx["split_type"] == "equal":
                        share = total / len(split_among)
                        for m in split_among:
                            ensure(m)
                            if m == paid_by:
                                # payer covered their own share — no net change for payer on this line
                                pass
                            else:
                                # m owes paid_by their share
                                balances[m] -= share
                                balances[paid_by] += share

                    else:  # custom
                        shares = tx.get("custom_shares", {})
                        for m, amt in shares.items():
                            ensure(m)
                            if m != paid_by:
                                balances[m] -= amt
                                balances[paid_by] += amt

                elif t == "settle":
                    ensure(tx["from_member"])
                    ensure(tx["to_member"])
                    balances[tx["from_member"]] += tx["amount"]  # debt reduced
                    balances[tx["to_member"]] -= tx["amount"]    # credit reduced

        # round to 2 dp
        return {k: round(v, 2) for k, v in sorted(balances.items())}


# ─────────────────────────────── Flask App ───────────────────────────────────

app = Flask(__name__)
blockchain: Blockchain = None   # set after arg parsing


@app.route("/", methods=["GET"])
def index():
    return render_template_string(DASHBOARD_HTML, port=blockchain.port)


@app.route("/chain", methods=["GET"])
def get_chain():
    return jsonify({
        "node": f"http://localhost:{blockchain.port}",
        "length": len(blockchain.chain),
        "chain": blockchain.chain,
    }), 200


@app.route("/transactions/new", methods=["POST"])
def new_transaction():
    tx = request.get_json()
    if not tx:
        return jsonify({"error": "No data provided"}), 400
    err = blockchain.add_transaction(tx)
    if err:
        return jsonify(err), 400
    return jsonify({
        "message": f"Transaction added to mempool (pending txns: {len(blockchain.pending_transactions)})",
        "transaction": tx,
    }), 201


@app.route("/mine", methods=["POST"])
def mine():
    if not blockchain.pending_transactions:
        return jsonify({"message": "No pending transactions to mine"}), 200
    miner = f"http://localhost:{blockchain.port}"
    block = blockchain.mine_block(miner)
    blockchain.broadcast_block(block)
    return jsonify({
        "message": f"Block #{block['index']} mined successfully!",
        "block": block,
    }), 201


@app.route("/balances", methods=["GET"])
def balances():
    return jsonify({
        "node": f"http://localhost:{blockchain.port}",
        "balances": blockchain.get_balances(),
        "note": "Positive = owed to member | Negative = member owes others",
    }), 200


@app.route("/pending", methods=["GET"])
def pending():
    return jsonify({
        "pending_transactions": blockchain.pending_transactions,
        "count": len(blockchain.pending_transactions),
    }), 200


@app.route("/nodes/register", methods=["POST"])
def register_nodes():
    data = request.get_json()
    nodes = data.get("nodes", [])
    if not nodes:
        return jsonify({"error": "Please supply a list of nodes"}), 400
    registered = []
    for node_url in nodes:
        parsed = urlparse(node_url)
        host = f"{parsed.scheme}://{parsed.netloc}"
        # Don't register self
        if f"localhost:{blockchain.port}" not in host and f"127.0.0.1:{blockchain.port}" not in host:
            blockchain.peers.add(host)
            registered.append(host)
    return jsonify({
        "message": f"Registered {len(registered)} peer(s)",
        "peers": list(blockchain.peers),
    }), 201


@app.route("/nodes/peers", methods=["GET"])
def list_peers():
    return jsonify({"peers": list(blockchain.peers)}), 200


@app.route("/nodes/broadcast_block", methods=["POST"])
def receive_broadcast():
    data = request.get_json()
    block = data.get("block")
    if not block:
        return jsonify({"error": "No block provided"}), 400
    result = blockchain.accept_broadcast_block(block)
    status_code = 201 if result["status"] == "accepted" else 200
    return jsonify(result), status_code


@app.route("/nodes/resolve", methods=["GET"])
def consensus():
    replaced = blockchain.resolve_conflicts()
    if replaced:
        return jsonify({
            "message": "Our chain was replaced by a longer valid chain",
            "chain_length": len(blockchain.chain),
        }), 200
    return jsonify({
        "message": "Our chain is authoritative — no replacement needed",
        "chain_length": len(blockchain.chain),
    }), 200


@app.route("/status", methods=["GET"])
def status():
    last = blockchain.chain[-1]
    return jsonify({
        "node": f"http://localhost:{blockchain.port}",
        "chain_length": len(blockchain.chain),
        "pending_transactions": len(blockchain.pending_transactions),
        "peers": list(blockchain.peers),
        "last_block_hash": last["hash"][:24] + "…",
        "last_block_index": last["index"],
    }), 200


# ─────────────────────────────── Entry point ─────────────────────────────────

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Expense Vault Blockchain Node")
    parser.add_argument("--port", type=int, default=5000, help="Port to run node on")
    args = parser.parse_args()

    blockchain = Blockchain(args.port)
    print(f"\n{'='*60}")
    print(f"  Decentralized Shared Expense Vault — Node :{args.port}")
    print(f"{'='*60}")
    print(f"  Chain file : {blockchain.chain_file}")
    print(f"  Endpoints  : http://localhost:{args.port}/")
    print(f"{'='*60}\n")

    app.run(host="127.0.0.1", port=args.port, debug=False)

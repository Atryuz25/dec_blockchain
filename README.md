# Decentralized Shared Expense Vault

A real multi-node blockchain system to manage shared expenses among group members (roommates, trips, clubs).  
No MetaMask, no real crypto — pure Python + Flask + localhost networking.

## Architecture

```
Node 1 (port 5000)  ←──gossip──→  Node 2 (port 5001)
        │                                  │
        └──────────gossip──→  Node 3 (port 5002)
```

Each node:
- Runs a Flask HTTP server
- Stores its own copy of the chain in `chain_<port>.json`
- Communicates with peers via REST API
- Mines blocks using Proof-of-Work (SHA-256, target: `0000...`)
- Broadcasts new blocks to all peers (gossip protocol)

## Transaction Types

| Type | Description |
|---|---|
| `deposit` | Member adds funds to the vault |
| `add_expense` | Log a shared expense (equal or custom split) |
| `settle` | One member pays another to clear dues |

## Quick Start

### 1. Install dependencies
```
pip install -r requirements.txt
```

### 2. Open 3 terminals and start nodes
```
# Terminal 1
start_node1.bat   (or: python node.py --port 5000)

# Terminal 2
start_node2.bat   (or: python node.py --port 5001)

# Terminal 3
start_node3.bat   (or: python node.py --port 5002)
```

### 3. Run the automated demo
```
python demo.py
```

This will:
1. Register all nodes as peers
2. Add deposits for Alice, Bob, Charlie (from Node 1)
3. Add group dinner expense — equal split (from Node 2)
4. Add hotel stay expense — custom split (from Node 3)
5. Mine blocks on different nodes → auto-broadcast to peers
6. Settle dues between members
7. Print final chain and balances from **all 3 nodes**
8. Assert all chains are **identical** ✅

## API Reference

| Method | Endpoint | Description |
|---|---|---|
| GET | `/chain` | Full blockchain |
| GET | `/balances` | Member balance sheet |
| GET | `/status` | Node status |
| GET | `/pending` | Mempool transactions |
| POST | `/transactions/new` | Add transaction |
| POST | `/mine` | Mine a block |
| POST | `/nodes/register` | Register peer nodes |
| GET | `/nodes/resolve` | Trigger consensus |
| POST | `/nodes/broadcast_block` | Receive a mined block |

## Example: Add a transaction manually

```bash
curl -X POST http://localhost:5000/transactions/new \
  -H "Content-Type: application/json" \
  -d '{"type":"deposit","member":"Alice","amount":5000}'
```

```bash
curl -X POST http://localhost:5000/transactions/new \
  -H "Content-Type: application/json" \
  -d '{
    "type": "add_expense",
    "description": "Dinner",
    "total_amount": 900,
    "paid_by": "Bob",
    "split_among": ["Alice","Bob","Charlie"],
    "split_type": "equal"
  }'
```

```bash
curl -X POST http://localhost:5000/mine
```

## Security Properties

- **Tamper-proof**: Changing any transaction breaks all subsequent hashes
- **Decentralized**: No single node controls the ledger
- **Consensus**: Longest valid chain wins (Nakamoto consensus)
- **Transparent**: Any node can query the full history

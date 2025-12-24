Blockself — Simple Python Blockchain (Flask + WebSocket)

Short description

A minimal experimental blockchain implementation with a Flask HTTP API and a WebSocket P2P server. Supports user registration, transactions, mining (PoW), IPFS file pinning (via Pinata), and simple peer syncing. Persistent data stored in JSON files.

Quick setup

- Python 3.12+ recommended
- Create & activate virtualenv (or use the included myenv)
  python -m venv venv
  source venv/bin/activate
- Install dependencies:
  pip install flask requests websockets nest_asyncio

Run

- Start the app:
  python app.py
- Flask HTTP API: http://localhost:5001
- WebSocket P2P: ws://localhost:8765

Important endpoints

- POST /register {name, cnic, password} — create account (initial balance: 5000)
- POST /add_transaction {senderCnic, senderPassword, receiverCnic, amount, ipfs_hash?}
- POST /mine_block — mine a new block (PoW difficulty = 4)
- GET /get_chain — fetch full blockchain
- POST /get_balance {cnic, password} — get user balance
- POST /upload_file (multipart/form-data file) — pins file to IPFS via Pinata
- POST /add_peer {peer_url} — add HTTP peer
- POST /add_websocket_peer {peer_url} — connect via WebSocket
- GET /get_peers, GET /get_users, POST /sync_chain, POST /sync_users

Persistence

Data is saved to these JSON files in the project root:
- users.json
- peers.json
- blockchain.json

Configuration

Pinata API keys are set in app.py constants (PINATA_API_KEY, PINATA_API_SECRET). For production use, move these to environment variables or a config file.

Notes

- This project is an educational/demo implementation — not secure or production-ready.
- Adjust mining difficulty and initial balances in app.py as needed.



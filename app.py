import hashlib
import time
import os
import requests
from flask import Flask, render_template, request, jsonify
import asyncio
import websockets
import json
import threading
import nest_asyncio
nest_asyncio.apply()

app = Flask(__name__)

# File paths for persistent storage
USERS_FILE = "users.json"
PEERS_FILE = "peers.json"
BLOCKCHAIN_FILE = "blockchain.json"
PINATA_API_KEY = 'bde0451da774f9258fe0'
PINATA_API_SECRET = 'f4229a8a27c70e98c8ac937b349f34dde2cca4008775b72da077fafb5f213361'

# Blockchain Data Structures
class Block:
    def __init__(self, data, hash, prev_hash, timestamp, nonce, transactions=None):
        self.data = data
        self.hash = hash
        self.prev_hash = prev_hash
        self.timestamp = timestamp
        self.nonce = nonce
        self.transactions = transactions or []

class Blockchain:
    def __init__(self):
        self.chain = self.load_blockchain()  # Load blockchain from file
        self.current_transactions = []
        self.difficulty = 4  # Proof-of-Work difficulty level
        if not self.chain:
            self.create_genesis_block()
        self.users = self.load_users()  # Load users from file
        self.peers = self.load_peers()  # Load peers from file

    def proof_of_work(self, block_data, prev_hash, timestamp):
        """ Perform Proof-of-Work to find a valid hash """
        nonce = 0
        while True:
            candidate_hash = self.hash_generator(f"{block_data}{prev_hash}{timestamp}{nonce}")
            if candidate_hash[:self.difficulty] == "0" * self.difficulty:
                return nonce, candidate_hash
            nonce += 1

    def create_genesis_block(self):
        """ Create the first block in the blockchain """
        genesis_block = Block(
            "Genesis Block",
            self.hash_generator("genesis_block"),
            "0",
            int(time.time()),
            nonce=0
        )
        self.chain.append(genesis_block)
        self.save_blockchain()  # Save the blockchain to file

    def add_peer(self, peer_url):
        """ Add a new peer to the network """
        if peer_url not in self.peers:
            self.peers.append(peer_url)
            self.save_peers()

    def get_user_details(self, cnic, password):
        """ Get user details using CNIC and password """
        user = self.users.get(cnic)
        if user and user['password'] == password:
            return {
                'name': user['name'],
                'address': user['address'],
                'balance': user['balance']
            }
        return None

    def sync_chain(self):
        """ Sync the blockchain with peers """
        for peer in self.peers:
            try:
                response = requests.get(f'{peer}/get_chain')
                if response.status_code == 200:
                    peer_chain = response.json()
                    if len(peer_chain) > len(self.chain):
                        self.chain = [Block(**block) for block in peer_chain]
                        print(f"Synced chain with peer {peer}")
                        self.save_blockchain()  # Save the synced blockchain
            except requests.exceptions.RequestException as e:
                print(f"Failed to sync with peer {peer}: {e}")

    def generate_public_address(self, name, cnic):
        """ Generate public address based on the CNIC and name """
        return hashlib.sha256((name + cnic + str(time.time())).encode()).hexdigest()

    def broadcast_new_block(self, block):
        """ Broadcast the newly mined block to all peers """
        for peer in self.peers:
            try:
                requests.post(f'{peer}/add_block', json={
                    'data': block.data,
                    'hash': block.hash,
                    'prev_hash': block.prev_hash,
                    'timestamp': block.timestamp,
                    'nonce': block.nonce,
                    'transactions': block.transactions
                })
            except requests.exceptions.RequestException as e:
                print(f"Failed to broadcast to peer {peer}: {e}")

    def verify_user_password(self, cnic, password):
        """ Verify user's CNIC and password """
        user = self.users.get(cnic)
        if user and user['password'] == password:
            return user, None
        return None, 'Invalid CNIC or password'


    def add_user(self, name, cnic, password):
        """ Add a new user to the blockchain """
        address = self.generate_public_address(name, cnic)
        self.users[cnic] = {
            'name': name,
            'cnic': cnic,
            'password': password,
            'address': address,
            'balance': 5000  # Initial balance
        }
        self.save_users()
        return address

    def hash_generator(self, data):
        """ Generate SHA-256 hash for the given data """
        result = hashlib.sha256(data.encode('utf-8'))
        return result.hexdigest()

    def load_users(self):
        """ Load users from a JSON file """
        if os.path.exists(USERS_FILE):
            with open(USERS_FILE, "r") as file:
                try:
                    return json.load(file)
                except json.JSONDecodeError:
                    return {}
        return {}

    def save_users(self):
        """ Save users to a JSON file """
        with open(USERS_FILE, "w") as file:
            json.dump(self.users, file, indent=4)

    def load_peers(self):
        """ Load peers from a JSON file """
        if os.path.exists(PEERS_FILE):
            with open(PEERS_FILE, "r") as file:
                try:
                    return json.load(file)
                except json.JSONDecodeError:
                    return []
        return []

    def save_peers(self):
        """ Save peers to a JSON file """
        with open(PEERS_FILE, "w") as file:
            json.dump(self.peers, file, indent=4)

    def load_blockchain(self):
        """ Load blockchain from a JSON file """
        if os.path.exists(BLOCKCHAIN_FILE):
            with open(BLOCKCHAIN_FILE, "r") as file:
                try:
                    chain_data = json.load(file)
                    return [Block(**block) for block in chain_data]
                except json.JSONDecodeError:
                    return []
        return []



    def save_blockchain(self):
        """ Save blockchain to a JSON file """
        with open(BLOCKCHAIN_FILE, "w") as file:
            json.dump([block.__dict__ for block in self.chain], file, indent=4)

    def add_transaction(self, sender, receiver, amount):
        """ Add a new transaction """
        sender_balance = self.users.get(sender)['balance']
        if sender_balance < amount:
            return {"error": "Insufficient balance"}

        sender_address = self.users.get(sender)['address']
        receiver_address = self.users.get(receiver)['address']

        transaction = {'sender': sender_address, 'receiver': receiver_address, 'amount': amount}
        self.current_transactions.append(transaction)

        # Update balances
        self.users[sender]['balance'] -= amount
        self.users[receiver]['balance'] += amount
        return {'message': 'Transaction added successfully!'}

    def mine_block(self):
        """ Mine a new block """
        last_block = self.chain[-1]
        timestamp = int(time.time())
        block_data = f"Block {len(self.chain) + 1}"
        prev_hash = last_block.hash

        # Perform Proof-of-Work
        nonce, block_hash = self.proof_of_work(block_data, prev_hash, timestamp)

        new_block = Block(
            data=block_data,
            hash=block_hash,
            prev_hash=prev_hash,
            timestamp=timestamp,
            nonce=nonce,
            transactions=self.current_transactions
        )
        self.chain.append(new_block)
        self.current_transactions = []  # Reset transactions
        self.save_blockchain()  # Save the updated blockchain

        # Broadcast the new block
        self.broadcast_new_block(new_block)

    def get_chain(self):
        """ Get the entire blockchain """
        return [block.__dict__ for block in self.chain]



    def get_balance(self, cnic):
        """ Get the balance of a user """
        user = self.users.get(cnic)
        if user:
            return user['balance']
        return None


blockchain = Blockchain()

def pin_file_to_ipfs(file):
    url = "https://api.pinata.cloud/pinning/pinFileToIPFS"
    headers = {
        "pinata_api_key": PINATA_API_KEY,
        "pinata_secret_api_key": PINATA_API_SECRET
    }

    try:
        # Pass the file object directly to the request
        response = requests.post(url, headers=headers, files={"file": file})

        # Handle the API response
        if response.status_code == 200:
            ipfs_hash = response.json().get("IpfsHash")
            print(f"File successfully pinned! IPFS Hash: {ipfs_hash}")
            return ipfs_hash
        else:
            # Log the error message returned by the Pinata API
            print(f"Error from Pinata: {response.status_code} - {response.text}")
            return None
    except Exception as e:
        # Log any exception that occurs during the file upload
        print(f"Error pinning file to IPFS: {e}")
        return None







# WebSocket Server for P2P Communication
connected_peers = set()

async def handle_peer(websocket, path):
    """Handle incoming peer connections."""
    connected_peers.add(websocket)
    try:
        async for message in websocket:
            data = json.loads(message)
            if data["type"] == "new_block":
                print(f"Received new block: {data['block']}")
                blockchain.chain.append(Block(**data["block"]))
                blockchain.save_blockchain()
            elif data["type"] == "transaction":
                print(f"Received transaction: {data['transaction']}")
                blockchain.add_transaction(**data["transaction"])
                blockchain.save_users()
    finally:
        connected_peers.remove(websocket)

async def broadcast_to_peers(data):
    """Broadcast data to all connected peers."""
    if connected_peers:
        message = json.dumps(data)
        await asyncio.wait([peer.send(message) for peer in connected_peers])

async def start_websocket_server():
    """Start WebSocket server."""
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    server = await websockets.serve(handle_peer, "0.0.0.0", 8765)
    loop.run_until_complete(server)
    loop.run_forever()


async def connect_to_peer(peer_url):
    """Connect to a new peer using WebSocket."""
    try:
        websocket = await websockets.connect(peer_url)
        connected_peers.add(websocket)
        print(f"Connected to peer: {peer_url}")
        # Optionally, send a welcome message or sync data
        await websocket.send(json.dumps({"type": "welcome", "message": "Hello, peer!"}))
    except Exception as e:
        print(f"Failed to connect to peer {peer_url}: {e}")



async def sync_with_peer(peer_url):
    """Sync blockchain with a new peer."""
    try:
        response = requests.get(f'{peer_url}/get_chain')
        if response.status_code == 200:
            peer_chain = response.json()
            if len(peer_chain) > len(blockchain.chain):
                blockchain.chain = [Block(**block) for block in peer_chain]
                blockchain.save_blockchain()
                print(f"Blockchain synced with peer {peer_url}")
    except Exception as e:
        print(f"Failed to sync with peer {peer_url}: {e}")

# Flask Routes
@app.route('/')
def index():
    return render_template('index.html')


@app.route('/add_transaction', methods=['POST'])
def add_transaction():
    try:
        data = request.get_json()
        sender_cnic = data['senderCnic']
        sender_password = data['senderPassword']
        receiver_cnic = data['receiverCnic']
        amount = data['amount']
        ipfs_hash = data.get('ipfs_hash')  # Optional IPFS hash

        # Verify sender's CNIC and password
        user_details = blockchain.get_user_details(sender_cnic, sender_password)
        if not user_details:
            return jsonify({'error': 'Invalid CNIC or password'}), 400

        # Check if sender has sufficient balance
        sender_balance = blockchain.get_balance(sender_cnic)
        if sender_balance < amount:
            return jsonify({'error': 'Insufficient balance'}), 400

        # Add the transaction to the blockchain
        result = blockchain.add_transaction(sender_cnic, receiver_cnic, amount)
        if 'error' in result:
            return jsonify(result), 400

        # If an IPFS hash is provided, add it to the transaction
        if ipfs_hash:
            blockchain.current_transactions[-1]['ipfs_hash'] = ipfs_hash

        # Update the users' balance in the blockchain and save to the JSON file
        blockchain.save_users()  # Save the updated users data to the file

        # Broadcast the transaction to all peers
        for peer in blockchain.peers:
            try:
                response = requests.post(f'{peer}/receive_transaction', json=data)
                if response.status_code != 200:
                    print(f"Failed to broadcast transaction to peer {peer}: {response.text}")
            except requests.exceptions.RequestException as e:
                print(f"Failed to broadcast transaction to peer {peer}: {e}")

        return jsonify({'message': 'Transaction added successfully and broadcasted!'}), 200
    except Exception as e:
        print(f"Error during transaction: {e}")
        return jsonify({'error': 'Internal error'}), 500


@app.route('/add_websocket_peer', methods=['POST'])
def add_websocket_peer():
    data = request.get_json()
    peer_url = data.get('peer_url')
    if not peer_url:
        return jsonify({"error": "Peer URL is required"}), 400

    # Add the peer asynchronously
    try:
        asyncio.run(connect_to_peer(peer_url))
        return jsonify({"message": f"Connected to WebSocket peer: {peer_url}"}), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/add_peer', methods=['POST'])
def add_peer():
    data = request.get_json()
    peer_url = data.get('peer_url')
    if not peer_url:
        return jsonify({'error': 'Peer URL is required'}), 400

    blockchain.add_peer(peer_url)
    return jsonify({'message': 'Peer added successfully!'})


@app.route('/get_chain', methods=['GET'])
def get_chain():
    # Return the entire blockchain in a proper format
    try:
        # Convert blockchain data into a serializable format
        chain_data = []
        for block in blockchain.get_chain():
            block_data = {
                'data': block['data'],
                'hash': block['hash'],
                'prev_hash': block['prev_hash'],
                'timestamp': block['timestamp'],
                'nonce': block['nonce'],
                'transactions': block['transactions']
            }
            chain_data.append(block_data)

        return jsonify(chain_data)
    except Exception as e:
        return jsonify({'error': 'Error fetching blockchain data: ' + str(e)}), 500



@app.route('/register', methods=['POST'])
def register():
    try:
        # Retrieve JSON data from the request
        data = request.get_json()
        name = data.get('name')
        cnic = data.get('cnic')
        password = data.get('password')

        # Validate input data
        if not name or not cnic or not password:
            return jsonify({'error': 'Missing fields. Please provide name, CNIC, and password.'}), 400

        # Check if CNIC already exists in the blockchain
        if cnic in blockchain.users:
            return jsonify({'error': 'CNIC already exists. Please use a different CNIC.'}), 400

        # Add new user to the blockchain and retrieve the generated address
        address = blockchain.add_user(name, cnic, password)

        # Broadcast the new user data to HTTP peers
        for peer in blockchain.peers:
            try:
                response = requests.post(f'{peer}/add_user', json={
                    'name': name,
                    'cnic': cnic,
                    'password': password,
                    'address': address,
                    'balance': 5000
                })
                if response.status_code != 200:
                    print(f"Failed to broadcast user to HTTP peer {peer}: {response.text}")
            except requests.exceptions.RequestException as e:
                print(f"Error broadcasting user to HTTP peer {peer}: {e}")

        # Broadcast the new user data to WebSocket peers
        try:
            asyncio.run(broadcast_to_peers({
                "type": "new_user",
                "user": {
                    'name': name,
                    'cnic': cnic,
                    'password': password,
                    'address': address,
                    'balance': 5000
                }
            }))
        except Exception as e:
            print(f"Error broadcasting user to WebSocket peers: {e}")

        return jsonify({'message': 'Account created and broadcasted successfully!', 'address': address})

    except Exception as e:
        # Log the full error stack for debugging
        print(f"Unexpected error during registration: {e}")
        return jsonify({'error': f"Internal error: {str(e)}"}), 500




@app.route('/get_peers', methods=['GET'])
def get_peers():
    return jsonify({'peers': blockchain.peers})

@app.route('/sync_chain', methods=['POST'])
def sync_chain():
    blockchain.sync_chain()
    return jsonify({'message': 'Chain synced with peers!'})


@app.route('/get_balance', methods=['POST'])
def get_balance():
    try:
        data = request.get_json()
        cnic = data.get('cnic')
        password = data.get('password')

        # Check if CNIC and password are provided
        if not cnic or not password:
            return jsonify({'error': 'CNIC and password are required'}), 400

        # Verify CNIC and password
        user_details, error = blockchain.verify_user_password(cnic, password)
        if not user_details:
            return jsonify({'error': error}), 400

        # Return the user's balance
        return jsonify({
            'name': user_details['name'],
            'address': user_details['address'],
            'balance': user_details['balance']
        })

    except Exception as e:
        print(f"Error fetching balance: {e}")
        return jsonify({'error': f"Internal error: {str(e)}"}), 500


@app.route('/receive_transaction', methods=['POST'])
def receive_transaction():
    data = request.get_json()
    sender_cnic = data['senderCnic']
    receiver_cnic = data['receiverCnic']
    amount = data['amount']

    # Add the transaction to the blockchain
    result = blockchain.add_transaction(sender_cnic, receiver_cnic, amount)
    if 'error' in result:
        return jsonify(result), 400

    return jsonify({'message': 'Transaction received and validated!'})




@app.route('/mine_block', methods=['POST'])
def mine_block():
    try:
        # Mine the block using Proof-of-Work
        blockchain.mine_block()

        # Get the latest mined block from the blockchain
        mined_block = blockchain.chain[-1]

        # Ensure the block is returned as a dictionary with all necessary attributes
        block_data = {
            'data': mined_block.data,
            'hash': mined_block.hash,
            'prev_hash': mined_block.prev_hash,
            'timestamp': mined_block.timestamp,
            'nonce': mined_block.nonce,
            'transactions': mined_block.transactions
        }

        # Broadcast the newly mined block to HTTP peers
        for peer in blockchain.peers:
            try:
                # Send the block data to each peer
                response = requests.post(f'{peer}/add_block', json=block_data)
                if response.status_code != 200:
                    print(f"Failed to broadcast block to HTTP peer {peer}: {response.text}")
            except requests.exceptions.RequestException as e:
                print(f"Failed to broadcast block to HTTP peer {peer}: {e}")

        # Broadcast the mined block to WebSocket peers
        try:
            asyncio.run(broadcast_to_peers({
                "type": "new_block",
                "block": block_data
            }))
        except Exception as e:
            print(f"Error broadcasting mined block to WebSocket peers: {e}")

        # Return a successful response to the client
        return jsonify({
            'message': 'Block mined and broadcasted successfully!',
            'chain_length': len(blockchain.chain),
            'mined_block': block_data  # Send the mined block as part of the response
        })

    except Exception as e:
        # Catch any errors during the block mining process
        print(f"Unexpected error during block mining: {e}")
        return jsonify({'error': f'Error mining block: {str(e)}'}), 500

@app.route('/sync_users', methods=['POST'])
def sync_users():
    try:
        # Sync the users from a peer (assuming the peer sends a request to this endpoint)
        for peer in blockchain.peers:
            try:
                # Send a GET request to get user data from peers
                response = requests.get(f'{peer}/get_users')
                if response.status_code == 200:
                    peer_users = response.json()
                    # Sync the user data with the peer
                    for cnic, user_data in peer_users.items():
                        if cnic not in blockchain.users:
                            blockchain.users[cnic] = user_data
                    blockchain.save_users()  # Save the updated users data to the file
                    print(f"Synced users with peer {peer}")
            except requests.exceptions.RequestException as e:
                print(f"Failed to sync users with peer {peer}: {e}")

        return jsonify({'message': 'Users data synced with peers successfully!'})

    except Exception as e:
        return jsonify({'error': f'Error syncing users: {str(e)}'}), 500

@app.route('/get_users', methods=['GET'])
def get_users():
    """ Return the list of users """
    return jsonify(blockchain.users)

@app.route('/upload_file', methods=['POST'])
def upload_file():
    """ Handle file uploads and pin them to IPFS """
    try:
        # Get the file from the request
        file = request.files.get('file')
        if file is None:
            return jsonify({"error": "No file provided"}), 400

        # Pin the file to IPFS using Pinata
        ipfs_hash = pin_file_to_ipfs(file)
        if ipfs_hash is None:
            return jsonify({"error": "Error uploading file to IPFS"}), 500

        # Return the IPFS hash (CID) of the uploaded file
        return jsonify({"ipfs_hash": ipfs_hash}), 200

    except Exception as e:
        print(f"Error uploading file: {e}")
        return jsonify({"error": f"Error uploading file: {str(e)}"}), 500


# Main Application Entry Point
def start_flask_app():
    app.run(debug=True, host="0.0.0.0", port=5001, use_reloader=False)

def start_websocket_thread():
    """Start WebSocket server in a separate thread."""
    websocket_thread = threading.Thread(target=asyncio.run, args=(start_websocket_server(),), daemon=True)
    websocket_thread.start()

if __name__ == "__main__":
    # Start Flask app in a separate thread
    flask_thread = threading.Thread(target=start_flask_app, daemon=True)
    flask_thread.start()

    # Create and run the WebSocket server in the main thread
    async def websocket_server():
        server = await websockets.serve(handle_peer, "0.0.0.0", 8765)
        print("WebSocket server running on ws://0.0.0.0:8765")
        await server.wait_closed()

    # Run the WebSocket server in the main thread's event loop
    asyncio.run(websocket_server())
// Handle account creation form submission
document.getElementById("registerForm").addEventListener("submit", function(e) {
    e.preventDefault();

    const name = document.getElementById("name").value;
    const cnic = document.getElementById("cnic").value;
    const password = document.getElementById("password").value;

    // Validate inputs (basic validation)
    if (!name || !cnic || !password) {
        alert("Please fill in all fields!");
        return;
    }

    fetch('/register', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json'  // Specify content type as JSON
        },
        body: JSON.stringify({
            name: name,
            cnic: cnic,
            password: password
        })
    })
    .then(response => response.json())
    .then(data => {
        if (data.error) {
            alert("Error: " + data.error);
        } else {
            alert("Account created! Address: " + data.address);
        }
    })
    .catch(error => alert('Error: ' + error));
});

// Handle transaction form submission
document.getElementById("transactionForm").addEventListener("submit", function(e) {
    e.preventDefault();

    const senderCnic = document.getElementById('senderCnic').value;
    const senderPassword = document.getElementById('senderPassword').value;
    const receiverCnic = document.getElementById('receiverCnic').value;
    const amount = parseFloat(document.getElementById('amount').value);

    fetch('/add_transaction', {
        method: 'POST',
        body: JSON.stringify({
            senderCnic: senderCnic,
            senderPassword: senderPassword,
            receiverCnic: receiverCnic,
            amount: amount
        }),
        headers: {
            'Content-Type': 'application/json'
        }
    })
    .then(response => response.json())
    .then(data => {
        if (data.error) {
            alert("Error: " + data.error);
        } else {
            alert(data.message); // Show success message
        }
    })
    .catch(error => {
        alert('Error: ' + error); // Show error message
    });
});

// Function to check balance
function checkBalance() {
    const userCNIC = document.getElementById('balanceCNIC').value;
    const userPassword = document.getElementById('balancePassword').value;

    fetch(`/get_balance`, {
        method: 'POST',
        body: JSON.stringify({
            cnic: userCNIC,
            password: userPassword
        }),
        headers: {
            'Content-Type': 'application/json'
        }
    })
    .then(response => response.json())
    .then(data => {
        if (data.error) {
            document.getElementById('balanceResult').innerText = data.error;
        } else {
            const name = data.name;
            const address = data.address;
            const balance = data.balance;
            document.getElementById('balanceResult').innerText = `
                Name: ${name}
                Address: ${address}
                Balance: ${balance} ICT
            `;
        }
    })
    .catch(error => {
        console.error('Error checking balance:', error);
        document.getElementById('balanceResult').innerText = 'Error checking balance';
    });
}

// Function to view the blockchain
function viewBlockchain() {
    fetch('/get_chain')
        .then(response => response.json())  // Parse the JSON response
        .then(data => {
            let blockchainData = document.getElementById("blockchainData");
            blockchainData.innerHTML = "";  // Clear previous content

            if (data.length === 0) {
                blockchainData.innerHTML = "<p>No blockchain data available.</p>";
                return;
            }

            // Create a formatted view of the blockchain data
            data.forEach((block, index) => {
                let blockDiv = document.createElement('div');
                blockDiv.classList.add('block');
                blockDiv.innerHTML = `
                    <h3>Block #${index + 1}</h3>
                    <p><strong>Data:</strong> ${block.data}</p>
                    <p><strong>Hash:</strong> ${block.hash}</p>
                    <p><strong>Previous Hash:</strong> ${block.prev_hash}</p>
                    <p><strong>Timestamp:</strong> ${new Date(block.timestamp * 1000).toLocaleString()}</p>
                    <p><strong>Transactions:</strong></p>
                    <ul>
                        ${block.transactions.map(txn => {
                            return `
                                <li>
                                    <strong>Sender:</strong> ${txn.sender} <br>
                                    <strong>Receiver:</strong> ${txn.receiver} <br>
                                    <strong>Amount:</strong> ${txn.amount} ICT
                                </li>
                            `;
                        }).join('')}
                    </ul>
                `;
                blockchainData.appendChild(blockDiv);
            });

            // Show the modal
            document.getElementById("blockchainViewModal").style.display = 'block';
        })
        .catch(error => {
            console.error('Error fetching blockchain data:', error);
            alert('Error fetching blockchain data');
        });
}

// Function to close the blockchain view modal
function closeBlockchainView() {
    document.getElementById("blockchainViewModal").style.display = 'none';
}

async function mineBlock() {
    try {
        const response = await fetch('/mine_block', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
        });

        const data = await response.json();

        if (response.ok) {
            console.log('Block mined successfully:', data);
            // Update the blockchain data on the frontend
            // Example: update the UI with the mined block information
            alert(data.message);  // Alert message after mining
        } else {
            console.error('Error mining block:', data.error);
        }
    } catch (error) {
        console.error('Error:', error);
    }
}
PAYMENT_ABI = [
    {
        "inputs": [{"internalType": "bytes32", "name": "evalId", "type": "bytes32"}],
        "name": "isPaid",
        "outputs": [{"internalType": "bool", "name": "", "type": "bool"}],
        "stateMutability": "view",
        "type": "function",
    }
]

REGISTRY_ABI = [
    {
        "inputs": [
            {"internalType": "bytes32", "name": "evalId", "type": "bytes32"},
            {"internalType": "bytes32", "name": "applicantCommitment", "type": "bytes32"},
            {"internalType": "uint8", "name": "scoreBucket", "type": "uint8"},
            {"internalType": "bytes32", "name": "summaryHash", "type": "bytes32"},
            {"internalType": "bytes32", "name": "modelVersionHash", "type": "bytes32"},
        ],
        "name": "commitEvaluation",
        "outputs": [],
        "stateMutability": "nonpayable",
        "type": "function",
    }
]

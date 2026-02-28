// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

contract EvaluationPayment {
    address public owner;
    uint256 public evaluationPrice;

    mapping(bytes32 => bool) private paidByEval;
    mapping(bytes32 => address) public payerOf;
    mapping(bytes32 => uint256) public paidAmountOf;

    event PaymentReceived(
        address indexed payer,
        uint256 indexed jobId,
        bytes32 indexed evalId,
        uint256 amount,
        uint256 timestamp
    );
    event EvaluationPriceUpdated(uint256 newPrice);

    error OnlyOwner();
    error InvalidPrice();
    error AlreadyPaid(bytes32 evalId);
    error IncorrectPaymentAmount(uint256 expected, uint256 received);

    modifier onlyOwner() {
        if (msg.sender != owner) {
            revert OnlyOwner();
        }
        _;
    }

    constructor(uint256 initialPrice) {
        owner = msg.sender;
        evaluationPrice = initialPrice;
    }

    function payForEvaluation(uint256 jobId, bytes32 evalId) external payable {
        if (paidByEval[evalId]) {
            revert AlreadyPaid(evalId);
        }
        if (msg.value != evaluationPrice) {
            revert IncorrectPaymentAmount(evaluationPrice, msg.value);
        }

        paidByEval[evalId] = true;
        payerOf[evalId] = msg.sender;
        paidAmountOf[evalId] = msg.value;

        emit PaymentReceived(msg.sender, jobId, evalId, msg.value, block.timestamp);
    }

    function isPaid(bytes32 evalId) external view returns (bool) {
        return paidByEval[evalId];
    }

    function setEvaluationPrice(uint256 price) external onlyOwner {
        if (price == 0) {
            revert InvalidPrice();
        }
        evaluationPrice = price;
        emit EvaluationPriceUpdated(price);
    }

    function withdraw(address payable to) external onlyOwner {
        uint256 amount = address(this).balance;
        (bool success, ) = to.call{value: amount}("");
        require(success, "Withdraw failed");
    }
}

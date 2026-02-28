// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

contract EvaluationRegistry {
    struct EvaluationRecord {
        bytes32 applicantCommitment;
        uint8 scoreBucket;
        bytes32 summaryHash;
        bytes32 modelVersionHash;
        uint256 timestamp;
        bool exists;
    }

    mapping(bytes32 => EvaluationRecord) private evaluations;
    address public owner;

    event EvaluationCommitted(
        bytes32 indexed evalId,
        bytes32 indexed summaryHash,
        uint8 scoreBucket,
        uint256 timestamp
    );

    error AlreadyCommitted(bytes32 evalId);
    error InvalidScoreBucket(uint8 scoreBucket);
    error EvaluationNotFound(bytes32 evalId);
    error OnlyOwner();

    modifier onlyOwner() {
        if (msg.sender != owner) {
            revert OnlyOwner();
        }
        _;
    }

    constructor() {
        owner = msg.sender;
    }

    function commitEvaluation(
        bytes32 evalId,
        bytes32 applicantCommitment,
        uint8 scoreBucket,
        bytes32 summaryHash,
        bytes32 modelVersionHash
    ) external onlyOwner {
        if (evaluations[evalId].exists) {
            revert AlreadyCommitted(evalId);
        }
        if (scoreBucket > 100) {
            revert InvalidScoreBucket(scoreBucket);
        }

        evaluations[evalId] = EvaluationRecord({
            applicantCommitment: applicantCommitment,
            scoreBucket: scoreBucket,
            summaryHash: summaryHash,
            modelVersionHash: modelVersionHash,
            timestamp: block.timestamp,
            exists: true
        });

        emit EvaluationCommitted(evalId, summaryHash, scoreBucket, block.timestamp);
    }

    function getEvaluation(bytes32 evalId) external view returns (EvaluationRecord memory) {
        EvaluationRecord memory record = evaluations[evalId];
        if (!record.exists) {
            revert EvaluationNotFound(evalId);
        }
        return record;
    }
}

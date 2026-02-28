const { expect } = require("chai");
const { ethers } = require("hardhat");
const { anyValue } = require("@nomicfoundation/hardhat-chai-matchers/withArgs");

describe("EvaluationRegistry", function () {
  it("commits evaluation and emits event", async function () {
    const [owner] = await ethers.getSigners();
    const Factory = await ethers.getContractFactory("EvaluationRegistry");
    const registry = await Factory.deploy();

    const evalId = ethers.id("eval-100");
    const applicantCommitment = ethers.id("applicant-commitment");
    const scoreBucket = 82;
    const summaryHash = ethers.id("summary-hash");
    const modelVersionHash = ethers.id("model-v1");

    await expect(
      registry
        .connect(owner)
        .commitEvaluation(evalId, applicantCommitment, scoreBucket, summaryHash, modelVersionHash)
    )
      .to.emit(registry, "EvaluationCommitted")
      .withArgs(evalId, summaryHash, scoreBucket, anyValue);

    const stored = await registry.getEvaluation(evalId);
    expect(stored.exists).to.equal(true);
    expect(stored.applicantCommitment).to.equal(applicantCommitment);
    expect(stored.summaryHash).to.equal(summaryHash);
    expect(stored.scoreBucket).to.equal(scoreBucket);
    expect(stored.modelVersionHash).to.equal(modelVersionHash);
  });

  it("rejects duplicate commits for same evalId", async function () {
    const [owner] = await ethers.getSigners();
    const Factory = await ethers.getContractFactory("EvaluationRegistry");
    const registry = await Factory.deploy();

    const evalId = ethers.id("eval-dup");
    const applicantCommitment = ethers.id("applicant-dup");
    const summaryHash = ethers.id("summary-dup");
    const modelVersionHash = ethers.id("model-v1");

    await registry
      .connect(owner)
      .commitEvaluation(evalId, applicantCommitment, 60, summaryHash, modelVersionHash);

    await expect(
      registry
        .connect(owner)
        .commitEvaluation(evalId, applicantCommitment, 65, summaryHash, modelVersionHash)
    ).to.be.revertedWithCustomError(registry, "AlreadyCommitted");
  });

  it("enforces owner-only commit", async function () {
    const [owner, other] = await ethers.getSigners();
    const Factory = await ethers.getContractFactory("EvaluationRegistry");
    const registry = await Factory.deploy();

    await expect(
      registry
        .connect(other)
        .commitEvaluation(
          ethers.id("eval-unauth"),
          ethers.id("commit"),
          70,
          ethers.id("summary"),
          ethers.id("model")
        )
    ).to.be.revertedWithCustomError(registry, "OnlyOwner");

    await expect(
      registry
        .connect(owner)
        .commitEvaluation(
          ethers.id("eval-ok"),
          ethers.id("commit-ok"),
          70,
          ethers.id("summary-ok"),
          ethers.id("model-ok")
        )
    ).to.not.be.reverted;
  });
});

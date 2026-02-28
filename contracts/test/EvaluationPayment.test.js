const { expect } = require("chai");
const { ethers } = require("hardhat");
const { anyValue } = require("@nomicfoundation/hardhat-chai-matchers/withArgs");

describe("EvaluationPayment", function () {
  const PRICE = ethers.parseEther("0.001");

  it("accepts exact payment and marks eval as paid", async function () {
    const [owner, user] = await ethers.getSigners();
    const Factory = await ethers.getContractFactory("EvaluationPayment");
    const contract = await Factory.deploy(PRICE);

    const evalId = ethers.id("eval-001");
    const jobId = 101;

    await expect(contract.connect(user).payForEvaluation(jobId, evalId, { value: PRICE }))
      .to.emit(contract, "PaymentReceived")
      .withArgs(user.address, jobId, evalId, PRICE, anyValue);

    expect(await contract.isPaid(evalId)).to.equal(true);
    expect(await contract.payerOf(evalId)).to.equal(user.address);
    expect(await contract.paidAmountOf(evalId)).to.equal(PRICE);
    expect(await ethers.provider.getBalance(await contract.getAddress())).to.equal(PRICE);
    expect(owner.address).to.not.equal(user.address);
  });

  it("rejects wrong amount and duplicate payment", async function () {
    const [, user] = await ethers.getSigners();
    const Factory = await ethers.getContractFactory("EvaluationPayment");
    const contract = await Factory.deploy(PRICE);
    const evalId = ethers.id("eval-002");

    await expect(
      contract.connect(user).payForEvaluation(1, evalId, { value: ethers.parseEther("0.0009") })
    ).to.be.revertedWithCustomError(contract, "IncorrectPaymentAmount");

    await contract.connect(user).payForEvaluation(1, evalId, { value: PRICE });
    await expect(contract.connect(user).payForEvaluation(1, evalId, { value: PRICE }))
      .to.be.revertedWithCustomError(contract, "AlreadyPaid");
  });

  it("allows owner to update price", async function () {
    const [owner, user] = await ethers.getSigners();
    const Factory = await ethers.getContractFactory("EvaluationPayment");
    const contract = await Factory.deploy(PRICE);

    await expect(contract.connect(user).setEvaluationPrice(1))
      .to.be.revertedWithCustomError(contract, "OnlyOwner");

    const newPrice = ethers.parseEther("0.002");
    await contract.connect(owner).setEvaluationPrice(newPrice);
    expect(await contract.evaluationPrice()).to.equal(newPrice);
  });
});

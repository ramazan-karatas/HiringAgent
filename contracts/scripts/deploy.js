const hre = require("hardhat");
require("dotenv").config();

async function main() {
  const [deployer] = await hre.ethers.getSigners();
  const price = BigInt(process.env.EVALUATION_PRICE_WEI || "1000000000000000");

  console.log(`Deploying with: ${deployer.address}`);
  console.log(`Evaluation price (wei): ${price.toString()}`);

  const Payment = await hre.ethers.getContractFactory("EvaluationPayment");
  const payment = await Payment.deploy(price);
  await payment.waitForDeployment();

  const Registry = await hre.ethers.getContractFactory("EvaluationRegistry");
  const registry = await Registry.deploy();
  await registry.waitForDeployment();

  console.log(`EvaluationPayment: ${await payment.getAddress()}`);
  console.log(`EvaluationRegistry: ${await registry.getAddress()}`);
}

main().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});

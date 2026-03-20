import { GenLayerClient } from "genlayer-js";
import * as fs from "fs";
import * as path from "path";

async function deploy() {
  const client = new GenLayerClient();

  const contractPath = path.join(
    __dirname,
    "../contracts/realworld_oracle.py"
  );
  const contractCode = fs.readFileSync(contractPath, "utf-8");

  console.log("🚀 Deploying RealWorldOracle contract...");

  const deployTx = await client.deployContract({
    code: contractCode,
    args: [], // constructor takes no args
  });

  console.log("✅ Contract deployed!");
  console.log("   Transaction hash:", deployTx.hash);
  console.log("   Contract address:", deployTx.contractAddress);
  console.log("");
  console.log(
    "📋 Copy this address into your frontend .env as NEXT_PUBLIC_CONTRACT_ADDRESS:"
  );
  console.log("   ", deployTx.contractAddress);
}

deploy().catch(console.error);

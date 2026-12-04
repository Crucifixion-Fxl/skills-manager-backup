"use strict";

const esbuild = require("esbuild");
const { bundleOptions } = require("./review_result_bundle_options.cjs");

const artifacts = {
  contract: ["review_result_contract.source.mjs", "review_result_contract.cjs"],
  renderer: ["render_review_result.entry.cjs", "render_review_result.js"],
};

const requested = process.argv[2];
if (requested !== undefined && !Object.hasOwn(artifacts, requested)) {
  throw new Error(`unknown review result artifact: ${requested}`);
}

const targets = requested === undefined ? Object.values(artifacts) : [artifacts[requested]];
for (const [entryPoint, outputFile] of targets) {
  esbuild.buildSync(bundleOptions(entryPoint, outputFile, true));
}

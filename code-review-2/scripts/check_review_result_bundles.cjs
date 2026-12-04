"use strict";

const fs = require("node:fs");
const path = require("node:path");
const esbuild = require("esbuild");
const { bundleOptions } = require("./review_result_bundle_options.cjs");

function checkBundle(entryPoint, outputFile) {
  const expected = esbuild.buildSync(bundleOptions(entryPoint, outputFile, false)).outputFiles[0].contents;
  const actual = fs.readFileSync(path.join(__dirname, outputFile));
  if (!Buffer.from(expected).equals(actual)) {
    throw new Error(`${outputFile} is stale; run npm run build:review-result-artifacts`);
  }
}

checkBundle("review_result_contract.source.mjs", "review_result_contract.cjs");
checkBundle("render_review_result.entry.cjs", "render_review_result.js");

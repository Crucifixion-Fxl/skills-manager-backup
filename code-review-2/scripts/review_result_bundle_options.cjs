"use strict";

const fs = require("node:fs");
const path = require("node:path");

const zodPackageDirectory = path.dirname(require.resolve("zod/package.json"));
const zodLicense = fs.readFileSync(path.join(zodPackageDirectory, "LICENSE"), "utf8").trimEnd();
const zodLicenseBanner = `/*\n${zodLicense}\n*/`;

function bundleOptions(entryPoint, outputFile, write) {
  return {
    absWorkingDir: __dirname,
    entryPoints: [entryPoint],
    outfile: outputFile,
    bundle: true,
    platform: "node",
    format: "cjs",
    target: "node18",
    legalComments: "inline",
    banner: { js: zodLicenseBanner },
    write,
  };
}

module.exports = { bundleOptions };

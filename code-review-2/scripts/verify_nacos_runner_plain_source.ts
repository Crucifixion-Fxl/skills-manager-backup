import { tool } from "@opencode-ai/plugin"
import fs from "node:fs"
import crypto from "node:crypto"
import { spawnSync } from "node:child_process"

// Only the already attested Skills installer replaces these literals.
const HELPER = __WITNESS_HELPER_JSON__
const NODE = __WITNESS_NODE_JSON__
const HELPER_SHA = __WITNESS_HELPER_SHA_JSON__
const SKILLS_SHA = __WITNESS_SKILLS_SHA_JSON__
const LIMITS = __WITNESS_LIMITS_JSON__

export default tool({
  description: "Independent trusted Skills capability nacos-plain-source-witness/v1. No arguments. Only native authenticated current project1055/MR424/head8536 may prove the fixed13 private419/85beb plain source objects against their 24551 bytes already approved in the internal1055 Root indexed diffs and seven fixed native Git trees. Source classification and reader scope remain private; no additional source-body disclosure. No private419 blob/raw/archive/member body read, no candidate code execution or policy self-authorization, no generic source access. Every invocation reauthenticates current job/pipeline/MR and Issue/merged-MR anchors. Returns complete bounded metadata/hash/byte correspondence or unknown; unknown stays incomplete. Success covers only these13 plain objects, not the old29 archive capability, whole review, score, approval, render, deployment or business acceptance. See trusted Skill references/nacos-archive-witness.md (plain-object section). Cannot approve its own Skills MR.",
  args: {},
  async execute(input) {
    const started = Date.now()
    let launched = false
    let callerPhase = "caller_validation"
    const phases = new Set(["installation", "read_meta", "native_identity", "related_anchor", "source_commit",
      "source_tree", "root_data", "reconstruct_scopes", "closing_identity", "complete",
      "caller_validation", "handler_execution", "caller_result_validation"])
    const reasons = new Set(["BUDGET_EXCEEDED", "NATIVE_IDENTITY_MISMATCH", "NATIVE_UNAVAILABLE", "RELATED_BINDING_UNAVAILABLE",
      "SOURCE_METADATA_UNAVAILABLE", "ROOT_DATA_UNAVAILABLE", "PLAIN_SOURCE_MISMATCH", "DEPENDENCY_UNAVAILABLE", "INSTALLATION_UNAVAILABLE", "WITNESS_UNAVAILABLE"])
    const classes = new Set(["Error", "TypeError", "SyntaxError", "RangeError", "ReferenceError"])
    const codes = new Set(["ENOENT", "EACCES", "EPERM", "ENOTDIR", "ELOOP", "ERR_INVALID_ARG_TYPE", "ERR_INVALID_ARG_VALUE", "ERR_OUT_OF_RANGE"])
    const object = (value: unknown): Record<string, unknown> => value !== null && typeof value === "object" && !Array.isArray(value)
      ? value as Record<string, unknown> : {}
    const pick = (allowed: Set<string>, value: unknown) => typeof value === "string" && allowed.has(value) ? value : "UNKNOWN"
    const count = (value: unknown, ceiling: number) => typeof value === "number" && Number.isSafeInteger(value)
      && value >= 0 && value <= ceiling ? value : null
    const errorDetail = (error: unknown) => {
      try {
        const detail = object(error)
        return {phase: callerPhase, error_class: pick(classes, detail.name), error_code: pick(codes, detail.code)}
      } catch { return {phase: callerPhase, error_class: "UNKNOWN", error_code: "UNKNOWN"} }
    }
    const finish = (value: Record<string, unknown>, origin: "caller" | "handler") => {
      try {
        const detail = object(value.diagnostic), budget = object(value.budget), usage = object(budget.usage)
        // Projection, not an exception/body dump. Never write a canonical review artifact.
        const summary = {schema: "nacos-plain-source-witness-diagnostic/v1", status: pick(new Set(["ok", "unknown"]), value.status),
          reason: pick(reasons, value.reason), phase: value.status === "ok" ? "complete" : pick(phases, detail.phase),
          error_class: pick(classes, detail.error_class), error_code: pick(codes, detail.error_code),
          metering: origin === "handler" ? "handler_reported" : pick(new Set(["caller_before_handler", "handler_interrupted_usage_unknown"]), budget.metering),
          requests: count(usage.requests, 2 * LIMITS.requests), http_bytes: count(usage.http_bytes, 2 * LIMITS.http_bytes),
          input_bytes: count(usage.input_bytes, 2 * LIMITS.input_bytes), milliseconds: count(usage.milliseconds, 5 * LIMITS.milliseconds),
          installer_skills_sha: SKILLS_SHA, expected_helper_sha256: HELPER_SHA}
        const line = "[nacos-plain-source] " + JSON.stringify(summary) + "\n"
        if (Buffer.byteLength(line) <= 1024) fs.writeSync(2, line)
      } catch { /* A missing/failed log must never change the proof or disclose the error. */ }
      return JSON.stringify(value)
    }
    const unavailable = (error?: unknown) => finish({status: "unknown", capability: "nacos-plain-source-witness/v1", reason: "INSTALLATION_UNAVAILABLE",
      diagnostic: errorDetail(error),
      budget: {limits: LIMITS, usage: {requests: launched ? null : 0, http_bytes: launched ? null : 0,
        input_bytes: launched ? null : 0, milliseconds: Date.now() - started},
        metering: launched ? "handler_interrupted_usage_unknown" : "caller_before_handler"}}, "caller")
    try {
      if (Object.keys(input).length !== 0 || fs.realpathSync(HELPER) !== HELPER || fs.lstatSync(HELPER).isSymbolicLink()) return unavailable()
      const fd = fs.openSync(HELPER, fs.constants.O_RDONLY | fs.constants.O_NOFOLLOW)
      let bytes: Buffer
      try {
        const stat = fs.fstatSync(fd)
        if (!stat.isFile() || stat.size > 65536) return unavailable()
        bytes = fs.readFileSync(fd)
        if (bytes.length !== stat.size) return unavailable()
      } finally { fs.closeSync(fd) }
      if (crypto.createHash("sha256").update(bytes).digest("hex") !== HELPER_SHA) return unavailable()
      const env: Record<string, string> = {PATH: "/usr/local/bin:/usr/bin:/bin", HOME: "/nonexistent",
        NACOS_WITNESS_HELPER_SHA: HELPER_SHA, NACOS_WITNESS_SKILLS_SHA: SKILLS_SHA}
      for (const key of ["CI_PROJECT_DIR", "CI_PROJECT_ID", "CI_PROJECT_PATH", "CI_PIPELINE_SOURCE",
        "CI_MERGE_REQUEST_EVENT_TYPE", "CI_MERGE_REQUEST_IID", "CI_COMMIT_SHA", "CI_MERGE_REQUEST_SOURCE_BRANCH_SHA",
        "CI_JOB_ID", "CI_PIPELINE_ID", "CI_JOB_TOKEN", "MR_USER_TOKEN", "REVIEW_DATA_DIR"]) {
        if (typeof process.env[key] === "string") env[key] = process.env[key]!
      }
      launched = true
      callerPhase = "handler_execution"
      const result = spawnSync(NODE, [HELPER], {env, encoding: "utf8", timeout: 48000, maxBuffer: 17000})
      if (result.status !== 0 || result.error || result.stderr || !result.stdout
        || Buffer.byteLength(result.stdout) > 16384) return unavailable(result.error)
      callerPhase = "caller_result_validation"
      const parsed = JSON.parse(result.stdout)
      if (!["ok", "unknown"].includes(parsed.status) || parsed.capability !== "nacos-plain-source-witness/v1") return unavailable()
      const d = object(parsed.diagnostic), b = object(parsed.budget), u = object(b.usage), limits = object(b.limits)
      if (parsed.diagnostic !== undefined && (Object.keys(d).sort().join() !== "error_class,error_code,phase"
        || ![...phases, "UNKNOWN"].includes(d.phase as string) || ![...classes, "UNKNOWN"].includes(d.error_class as string)
        || ![...codes, "UNKNOWN"].includes(d.error_code as string))) return unavailable()
      if (parsed.status === "unknown" && (Object.keys(parsed).some(key => !["status", "capability", "reason", "budget", "diagnostic"].includes(key))
        || !reasons.has(parsed.reason) || Object.keys(b).sort().join() !== "limits,usage"
        || Object.keys(u).sort().join() !== "http_bytes,input_bytes,milliseconds,requests"
        || Object.keys(limits).length !== Object.keys(LIMITS).length || Object.entries(LIMITS).some(([key, v]) => limits[key] !== v)
        || [count(u.requests, 2 * LIMITS.requests), count(u.http_bytes, 2 * LIMITS.http_bytes),
          count(u.input_bytes, 2 * LIMITS.input_bytes), count(u.milliseconds, 5 * LIMITS.milliseconds)].includes(null))) return unavailable()
      return finish(parsed, "handler")
    } catch (error) { return unavailable(error) }
  },
})

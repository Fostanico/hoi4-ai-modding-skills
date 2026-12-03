#!/usr/bin/env node
/**
 * Offline smoke test for the npm CLI wrapper (bin/hoi4-ai-modding-skills.mjs)
 * and direct MCP bin shims (hoi4-local-mcp / hoi4-desktop-mcp).
 */

import assert from "node:assert/strict";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { spawn, spawnSync } from "node:child_process";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const REPO_ROOT = path.resolve(__dirname, "..");
const CLI = path.join(REPO_ROOT, "bin", "hoi4-ai-modding-skills.mjs");
const LOCAL_SHIM = path.join(REPO_ROOT, "bin", "hoi4-local-mcp.mjs");
const DESKTOP_SHIM = path.join(REPO_ROOT, "bin", "hoi4-desktop-mcp.mjs");

function runNode(script, args = []) {
  const res = spawnSync(process.execPath, [script, ...args], {
    cwd: REPO_ROOT,
    encoding: "utf8",
    windowsHide: true,
  });
  assert.equal(res.status, 0, `Command failed (${script} ${args.join(" ")}):\n${res.stderr}\n${res.stdout}`);
  return res.stdout;
}

function testMcpShim(script, expectedToolCount) {
  return new Promise((resolve, reject) => {
    const child = spawn(process.execPath, [script], {
      cwd: REPO_ROOT,
      stdio: ["pipe", "pipe", "pipe"],
      windowsHide: true,
    });
    let buffer = "";
    let stderr = "";
    const responses = [];
    const timer = setTimeout(() => {
      child.kill();
      reject(new Error(`Timed out waiting for MCP shim ${path.basename(script)}: ${stderr}`));
    }, 15000);

    child.stderr.setEncoding("utf8");
    child.stderr.on("data", (chunk) => {
      stderr += chunk;
    });
    child.stdout.setEncoding("utf8");
    child.stdout.on("data", (chunk) => {
      buffer += chunk;
      let nl;
      while ((nl = buffer.indexOf("\n")) !== -1) {
        const line = buffer.slice(0, nl).trim();
        buffer = buffer.slice(nl + 1);
        if (!line) continue;
        try {
          responses.push(JSON.parse(line));
        } catch (err) {
          clearTimeout(timer);
          child.kill();
          reject(new Error(`Invalid JSON-RPC line from ${path.basename(script)}: ${line}`));
          return;
        }
        if (responses.length >= 2) {
          clearTimeout(timer);
          child.stdin.end();
        }
      }
    });
    child.on("close", (code) => {
      clearTimeout(timer);
      if (responses.length < 2) {
        reject(new Error(`MCP shim ${path.basename(script)} exited (${code}) before 2 responses. stderr=${stderr}`));
        return;
      }
      try {
        const init = responses.find((r) => r.id === 1);
        const listed = responses.find((r) => r.id === 2);
        assert.ok(init?.result?.serverInfo?.name, "Missing serverInfo in initialize response");
        assert.equal(
          listed?.result?.tools?.length,
          expectedToolCount,
          `Expected ${expectedToolCount} tools from ${path.basename(script)}, got ${listed?.result?.tools?.length}`
        );
        resolve();
      } catch (err) {
        reject(err);
      }
    });

    child.stdin.write(
      JSON.stringify({
        jsonrpc: "2.0",
        id: 1,
        method: "initialize",
        params: {
          protocolVersion: "2025-11-25",
          capabilities: {},
          clientInfo: { name: "npm-cli-test", version: "1.0.0" },
        },
      }) + "\n"
    );
    child.stdin.write(JSON.stringify({ jsonrpc: "2.0", id: 2, method: "tools/list", params: {} }) + "\n");
  });
}

async function main() {
  // 1. Version, help, paths, doctor
  const pkg = JSON.parse(fs.readFileSync(path.join(REPO_ROOT, "package.json"), "utf8"));
  const ver = runNode(CLI, ["--version"]).trim();
  assert.equal(ver, pkg.version, "CLI --version must match package.json");

  const doctor = JSON.parse(runNode(CLI, ["doctor"]));
  assert.equal(doctor.skills_ok, true, "doctor skills_ok failed");
  assert.equal(doctor.mcp_files_ok, true, "doctor mcp_files_ok failed");

  const pathsInfo = JSON.parse(runNode(CLI, ["paths"]));
  assert.equal(pathsInfo.skills.length, 3, "paths must list 3 skills");

  // 2. Offline console command lookup
  const consoleOut = JSON.parse(runNode(CLI, ["console", "eval_effect", "--json"]));
  assert.equal(consoleOut.matches[0]?.name, "eval_effect", "console lookup failed for eval_effect");

  // 3. Install all 3 skills into a temp directory
  const tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), "hoi4-npm-install-"));
  try {
    runNode(CLI, ["install", "--target", "cursor", "--project", tmpDir]);
    for (const s of ["hoi4-content-builder", "hoi4-pdx-modding", "hoi4-review-debug"]) {
      assert.ok(
        fs.existsSync(path.join(tmpDir, ".cursor", "skills", s, "SKILL.md")),
        `Missing installed SKILL.md for ${s}`
      );
    }
    assert.ok(
      fs.existsSync(path.join(tmpDir, ".cursor", "skills", "hoi4-pdx-modding", "references", "console-commands.md")),
      "Missing installed console-commands.md"
    );
  } finally {
    fs.rmSync(tmpDir, { recursive: true, force: true });
  }

  // 4. MCP shims over stdio (when Python 3 is available)
  if (doctor.python3) {
    await testMcpShim(LOCAL_SHIM, 6);
    if (process.platform === "win32") {
      await testMcpShim(DESKTOP_SHIM, 14);
    }
  }

  console.log("npm CLI & MCP shim smoke tests passed.");
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});

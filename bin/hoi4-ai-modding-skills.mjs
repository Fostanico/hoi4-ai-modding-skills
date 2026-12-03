#!/usr/bin/env node
/**
 * Zero-dependency cross-platform CLI for hoi4-ai-modding-skills.
 *
 * Subcommands:
 *   install       Copy all three HOI4 Agent Skills into project or global agent folders
 *   mcp           Run the read-only hoi4_local MCP server over stdio
 *   desktop-mcp   Run the opt-in Windows hoi4_desktop MCP server over stdio
 *   console       Search the bundled 458-entry HOI4 1.20 console command catalog
 *   paths         Print package paths and ready-to-paste MCP client snippets
 *   doctor        Check Node.js, Python 3, bundled skills, and MCP server files
 */

import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { spawn, spawnSync } from "node:child_process";
import { fileURLToPath } from "node:url";

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
export const PACKAGE_ROOT = path.resolve(__dirname, "..");
export const SKILLS_ROOT = path.join(PACKAGE_ROOT, "skills");
export const MCP_ROOT = path.join(PACKAGE_ROOT, "mcp-server");
export const SKILL_NAMES = [
  "hoi4-content-builder",
  "hoi4-pdx-modding",
  "hoi4-review-debug",
];

function readPackageMeta() {
  const raw = fs.readFileSync(path.join(PACKAGE_ROOT, "package.json"), "utf8");
  return JSON.parse(raw);
}

export function detectPython3() {
  const override = process.env.HOI4_PYTHON;
  const candidates = [];
  if (override && override.trim()) {
    candidates.push({ command: override.trim(), prefixArgs: [] });
  }
  if (process.platform === "win32") {
    candidates.push(
      { command: "py", prefixArgs: ["-3"] },
      { command: "python", prefixArgs: [] },
      { command: "python3", prefixArgs: [] }
    );
  } else {
    candidates.push(
      { command: "python3", prefixArgs: [] },
      { command: "python", prefixArgs: [] }
    );
  }

  for (const cand of candidates) {
    const check = spawnSync(
      cand.command,
      [...cand.prefixArgs, "-c", "import sys; assert sys.version_info >= (3, 10)"],
      { stdio: "ignore", windowsHide: true }
    );
    if (check.status === 0) {
      return cand;
    }
  }
  return null;
}

export function spawnPythonMcp(scriptFilename, extraArgs = []) {
  const scriptPath = path.join(MCP_ROOT, scriptFilename);
  if (!fs.existsSync(scriptPath)) {
    process.stderr.write(`[hoi4-ai-modding-skills] Missing bundled server: ${scriptPath}\n`);
    process.exit(1);
  }
  if (scriptFilename === "hoi4_desktop_mcp.py" && process.platform !== "win32") {
    process.stderr.write(
      "[hoi4-ai-modding-skills] hoi4_desktop MCP relies on Windows Win32 APIs and currently supports Windows only.\n"
    );
    process.exit(1);
  }
  const py = detectPython3();
  if (!py) {
    process.stderr.write(
      "[hoi4-ai-modding-skills] Python 3.10+ is required to run the bundled MCP server. " +
        "Install Python 3 or set HOI4_PYTHON to your python executable.\n"
    );
    process.exit(1);
  }

  // Keep stdout 100% untouched for MCP JSON-RPC framing.
  const child = spawn(
    py.command,
    [...py.prefixArgs, "-u", scriptPath, ...extraArgs],
    {
      cwd: PACKAGE_ROOT,
      stdio: "inherit",
      windowsHide: true,
    }
  );

  for (const sig of ["SIGINT", "SIGTERM"]) {
    process.on(sig, () => {
      if (!child.killed) {
        child.kill(sig);
      }
    });
  }
  child.on("error", (err) => {
    process.stderr.write(`[hoi4-ai-modding-skills] Failed to start MCP server: ${err.message}\n`);
    process.exit(1);
  });
  child.on("exit", (code, signal) => {
    if (signal) {
      process.kill(process.pid, signal);
    } else {
      process.exit(code ?? 0);
    }
  });
}

function copyTreeClean(srcDir, dstDir) {
  let count = 0;
  fs.mkdirSync(dstDir, { recursive: true });
  for (const entry of fs.readdirSync(srcDir, { withFileTypes: true })) {
    if (entry.name === "__pycache__" || entry.name === ".DS_Store") {
      continue;
    }
    const srcPath = path.join(srcDir, entry.name);
    const dstPath = path.join(dstDir, entry.name);
    if (entry.isDirectory()) {
      count += copyTreeClean(srcPath, dstPath);
    } else if (entry.isFile()) {
      fs.copyFileSync(srcPath, dstPath);
      count += 1;
    }
  }
  return count;
}

function resolveTargetDirs(opts) {
  if (opts.dest) {
    return [path.resolve(opts.dest)];
  }
  const base = opts.global ? os.homedir() : path.resolve(opts.project || process.cwd());
  const target = (opts.target || "agents").toLowerCase();
  const mapping = {
    agents: [path.join(base, ".agents", "skills")],
    codex: [path.join(base, ".agents", "skills")],
    cursor: [path.join(base, ".cursor", "skills")],
    claude: [path.join(base, ".claude", "skills")],
    gemini: [path.join(base, ".gemini", "skills")],
    all: [
      path.join(base, ".agents", "skills"),
      path.join(base, ".cursor", "skills"),
      path.join(base, ".claude", "skills"),
    ],
  };
  if (!mapping[target]) {
    throw new Error(
      `Unsupported --target "${opts.target}". Choose one of: agents, codex, cursor, claude, gemini, all.`
    );
  }
  return mapping[target];
}

function parseFlags(argv) {
  const positional = [];
  const flags = {};
  for (let i = 0; i < argv.length; i += 1) {
    const arg = argv[i];
    if (arg === "--") {
      positional.push(...argv.slice(i + 1));
      break;
    }
    if (arg.startsWith("--")) {
      const eq = arg.indexOf("=");
      if (eq !== -1) {
        flags[arg.slice(2, eq)] = arg.slice(eq + 1);
      } else {
        const key = arg.slice(2);
        const next = argv[i + 1];
        if (next !== undefined && !next.startsWith("-")) {
          flags[key] = next;
          i += 1;
        } else {
          flags[key] = true;
        }
      }
    } else if (arg.startsWith("-") && arg.length === 2) {
      const shortMap = { g: "global", p: "project", t: "target", d: "dest", h: "help", v: "version", n: "limit" };
      const key = shortMap[arg[1]] || arg[1];
      if (key === "global" || key === "help" || key === "version") {
        flags[key] = true;
      } else if (argv[i + 1] !== undefined) {
        flags[key] = argv[i + 1];
        i += 1;
      } else {
        flags[key] = true;
      }
    } else {
      positional.push(arg);
    }
  }
  return { positional, flags };
}

function cmdInstall(argv) {
  const { flags } = parseFlags(argv);
  const destinations = resolveTargetDirs({
    target: typeof flags.target === "string" ? flags.target : "agents",
    global: Boolean(flags.global),
    project: typeof flags.project === "string" ? flags.project : undefined,
    dest: typeof flags.dest === "string" ? flags.dest : undefined,
  });
  const dryRun = Boolean(flags["dry-run"]);

  for (const destRoot of destinations) {
    if (dryRun) {
      console.log(`[dry-run] Would install ${SKILL_NAMES.join(", ")} -> ${destRoot}`);
      continue;
    }
    fs.mkdirSync(destRoot, { recursive: true });
    let totalFiles = 0;
    for (const skillName of SKILL_NAMES) {
      const src = path.join(SKILLS_ROOT, skillName);
      const dst = path.join(destRoot, skillName);
      if (fs.existsSync(dst)) {
        fs.rmSync(dst, { recursive: true, force: true });
      }
      totalFiles += copyTreeClean(src, dst);
    }
    console.log(`Installed all 3 HOI4 skills (${totalFiles} files) -> ${destRoot}`);
  }
  if (!dryRun) {
    console.log("Restart or open a fresh agent session to load the updated skills.");
  }
}

function cmdConsole(argv) {
  const { positional, flags } = parseFlags(argv);
  const catalogPath = path.join(MCP_ROOT, "hoi4_console_commands.json");
  const data = JSON.parse(fs.readFileSync(catalogPath, "utf8"));
  const query = positional.join(" ").trim().toLowerCase();
  const category = typeof flags.category === "string" ? flags.category.toLowerCase() : "all";
  const includeDev = Boolean(flags.all);
  const limit = Math.max(1, Math.min(50, Number(flags.limit || 15) || 15));

  let list = data.commands;
  if (category !== "all") {
    list = list.filter((c) => c.category === category);
  }
  if (!includeDev) {
    list = list.filter((c) => c.release_available !== false);
  }

  let matches;
  if (!query) {
    matches = list
      .slice()
      .sort((a, b) => Number(Boolean(b.examples || b.notes)) - Number(Boolean(a.examples || a.notes)))
      .slice(0, limit);
  } else {
    const scored = [];
    for (const c of list) {
      const name = c.name.toLowerCase();
      const aliases = (c.aliases || []).map((a) => a.toLowerCase());
      const keywords = (c.keywords || []).map((k) => k.toLowerCase());
      const desc = (c.description || "").toLowerCase();
      const notes = (c.notes || "").toLowerCase();
      let score = 0;
      if (name === query) score = 1000;
      else if (aliases.includes(query)) score = 950;
      else if (name.startsWith(query)) score = 700;
      else if (aliases.some((a) => a.startsWith(query))) score = 650;
      else if (keywords.includes(query)) score = 600;
      else if (name.includes(query) || keywords.some((k) => k.includes(query))) score = 450;
      else if (desc.includes(query) || notes.includes(query)) score = 300;
      if (score > 0) scored.push([score, c]);
    }
    scored.sort((a, b) => b[0] - a[0] || a[1].name.localeCompare(b[1].name));
    matches = scored.slice(0, limit).map((pair) => pair[1]);
  }

  if (flags.json) {
    console.log(JSON.stringify({ game_version: data.game_version, query, count: matches.length, matches }, null, 2));
    return;
  }

  console.log(`HOI4 Console Catalog (${data.game_version}) — showing ${matches.length} match(es):`);
  for (const m of matches) {
    const aliasStr = m.aliases && m.aliases.length ? ` (aliases: ${m.aliases.join(", ")})` : "";
    const argStr = m.arguments ? ` ${m.arguments}` : "";
    const devTag = m.release_available === false ? " [DEV-ONLY]" : "";
    const aiTag = m.affects_ai ? " [AFFECTS AI]" : "";
    console.log(`\n  ${m.name}${argStr}${aliasStr}${devTag}${aiTag}`);
    if (m.description) console.log(`    ${m.description}`);
    if (m.examples && m.examples.length) console.log(`    eg: ${m.examples.join(" | ")}`);
    if (m.notes) console.log(`    note: ${m.notes}`);
  }
}

function cmdPaths() {
  const meta = readPackageMeta();
  const info = {
    name: meta.name,
    version: meta.version,
    package_root: PACKAGE_ROOT,
    skills_root: SKILLS_ROOT,
    skills: SKILL_NAMES.map((s) => path.join(SKILLS_ROOT, s)),
    mcp_servers: {
      hoi4_local: {
        command: "npx",
        args: ["-y", "hoi4-ai-modding-skills", "mcp"],
      },
      hoi4_desktop: {
        command: "npx",
        args: ["-y", "hoi4-ai-modding-skills", "desktop-mcp"],
      },
    },
  };
  console.log(JSON.stringify(info, null, 2));
}

function cmdDoctor() {
  const meta = readPackageMeta();
  const py = detectPython3();
  const missingSkills = SKILL_NAMES.filter((s) => !fs.existsSync(path.join(SKILLS_ROOT, s, "SKILL.md")));
  const missingMcp = ["hoi4_mcp.py", "hoi4_desktop_mcp.py", "hoi4_console_catalog.py", "hoi4_console_commands.json"]
    .filter((f) => !fs.existsSync(path.join(MCP_ROOT, f)));

  const report = {
    package: `${meta.name}@${meta.version}`,
    platform: process.platform,
    node: process.version,
    python3: py ? `${py.command} ${py.prefixArgs.join(" ")}`.trim() : null,
    skills_ok: missingSkills.length === 0,
    mcp_files_ok: missingMcp.length === 0,
    desktop_mcp_supported: process.platform === "win32",
    missing_skills: missingSkills,
    missing_mcp: missingMcp,
  };
  console.log(JSON.stringify(report, null, 2));
  if (!report.skills_ok || !report.mcp_files_ok) {
    process.exit(1);
  }
}

function printHelp() {
  const meta = readPackageMeta();
  console.log(`${meta.name} v${meta.version}

Usage:
  npx -y hoi4-ai-modding-skills <command> [options]

Commands:
  install [--target agents|cursor|claude|gemini|all] [--global] [--project <dir>] [--dest <dir>] [--dry-run]
      Copy all 3 HOI4 Agent Skills (hoi4-review-debug, hoi4-pdx-modding, hoi4-content-builder).
  mcp
      Start the read-only hoi4_local MCP server over stdio (6 tools, requires Python 3.10+).
  desktop-mcp
      Start the opt-in Windows hoi4_desktop MCP server over stdio (14 tools, Windows + Python 3.10+).
  console [query] [--category <name>] [--all] [--limit <n>] [--json]
      Search all 458 HOI4 1.20 console commands & tweakables offline.
  paths
      Print bundled skill paths and ready-to-paste MCP client configuration snippets.
  doctor
      Verify Node.js, Python 3, bundled skills, and MCP server files.

Direct MCP binaries:
  npx -y -p hoi4-ai-modding-skills hoi4-local-mcp
  npx -y -p hoi4-ai-modding-skills hoi4-desktop-mcp
`);
}

export function runCli(argv = process.argv.slice(2)) {
  const cmd = argv[0];
  if (!cmd || cmd === "-h" || cmd === "--help" || cmd === "help") {
    printHelp();
    return;
  }
  if (cmd === "-v" || cmd === "--version" || cmd === "version") {
    console.log(readPackageMeta().version);
    return;
  }
  if (cmd === "install") {
    cmdInstall(argv.slice(1));
    return;
  }
  if (cmd === "mcp" || cmd === "local-mcp") {
    spawnPythonMcp("hoi4_mcp.py", argv.slice(1));
    return;
  }
  if (cmd === "desktop-mcp") {
    spawnPythonMcp("hoi4_desktop_mcp.py", argv.slice(1));
    return;
  }
  if (cmd === "console") {
    cmdConsole(argv.slice(1));
    return;
  }
  if (cmd === "paths") {
    cmdPaths();
    return;
  }
  if (cmd === "doctor") {
    cmdDoctor();
    return;
  }
  process.stderr.write(`Unknown command: ${cmd}\nRun with --help to see available commands.\n`);
  process.exit(2);
}

if (process.argv[1] && path.resolve(process.argv[1]) === __filename) {
  try {
    runCli();
  } catch (err) {
    process.stderr.write(`[hoi4-ai-modding-skills] ${err.message}\n`);
    process.exit(1);
  }
}

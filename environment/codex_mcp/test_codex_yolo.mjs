import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { existsSync, mkdtempSync, readFileSync, rmSync, writeFileSync, chmodSync } from "node:fs";
import { createRequire } from "node:module";
import os from "node:os";
import path from "node:path";
import { pathToFileURL } from "node:url";

function parseArgs(argv) {
  const opts = {
    installDir: path.join(os.homedir(), ".antigravity-tools", "antigravity-codex-mcp"),
    configDir: process.env.ANTIGRAVITY_CONFIG_DIR?.trim() || path.join(os.homedir(), ".gemini", "config"),
    skipLive: false,
    mock: false,
    codexBin: process.env.CODEX_BIN?.trim() || "",
  };

  for (let i = 0; i < argv.length; i += 1) {
    const arg = argv[i];
    if (arg === "--install-dir" && argv[i + 1]) {
      opts.installDir = path.resolve(argv[++i]);
    } else if (arg.startsWith("--install-dir=")) {
      opts.installDir = path.resolve(arg.slice("--install-dir=".length));
    } else if (arg === "--config-dir" && argv[i + 1]) {
      opts.configDir = path.resolve(argv[++i]);
    } else if (arg.startsWith("--config-dir=")) {
      opts.configDir = path.resolve(arg.slice("--config-dir=".length));
    } else if (arg === "--codex-bin" && argv[i + 1]) {
      opts.codexBin = argv[++i];
    } else if (arg.startsWith("--codex-bin=")) {
      opts.codexBin = arg.slice("--codex-bin=".length);
    } else if (arg === "--skip-live") {
      opts.skipLive = true;
    } else if (arg === "--mock") {
      opts.mock = true;
    } else if (arg === "--help" || arg === "-h") {
      console.log(
        [
          "Usage: node test_codex_yolo.mjs [options]",
          "",
          "Options:",
          "  --install-dir=<path>  Path to cloned antigravity-codex-mcp repo",
          "  --config-dir=<path>   Antigravity config dir (default ~/.gemini/config)",
          "  --codex-bin=<path>    Override codex binary path",
          "  --skip-live           Skip live ChatGPT/Codex API calls (verify config & CLI flags only)",
          "  --mock                Run MCP stdio end-to-end check against a local mock Codex binary",
        ].join("\n"),
      );
      process.exit(0);
    }
  }
  return opts;
}

function runCommand(command, args, options = {}) {
  return spawnSync(command, args, {
    encoding: "utf8",
    windowsHide: true,
    timeout: options.timeout ?? 120_000,
    ...options,
  });
}

function parseMcpToolJson(res) {
  assert.ok(Array.isArray(res?.content) && res.content.length > 0, "Expected non-empty MCP content");
  const textItem = res.content.find((c) => c.type === "text");
  assert.ok(textItem, "Expected text item in MCP tool response");
  return JSON.parse(textItem.text);
}

function createMockCodexScript(tempDir) {
  const mockPath = path.join(tempDir, "mock-codex.mjs");
  const code = `#!/usr/bin/env node
import { writeFileSync } from "node:fs";

const args = process.argv.slice(2);
let outPath = null;
for (let i = 0; i < args.length; i += 1) {
  if (args[i] === "-o" && args[i + 1]) {
    outPath = args[i + 1];
    i += 1;
  }
}

const chunks = [];
for await (const chunk of process.stdin) {
  chunks.push(chunk);
}
const prompt = Buffer.concat(chunks).toString("utf8").trim();
const hasFullAccess = args.includes("danger-full-access");
const hasApprovalNever = args.some((a) => a === 'approval_policy="never"');
const msg = JSON.stringify({
  token: "MCP_YOLO_OK",
  args,
  hasFullAccess,
  hasApprovalNever,
  promptPreview: prompt.slice(0, 80),
});

if (outPath) {
  writeFileSync(outPath, msg, "utf8");
}

console.log(JSON.stringify({ type: "thread.started", thread_id: "00000000-0000-4000-8000-000000000001" }));
console.log(JSON.stringify({ type: "item.completed", item: { id: "item_1", type: "agent_message", text: msg } }));
console.log(JSON.stringify({ type: "turn.completed", usage: { input_tokens: 12, cached_input_tokens: 0, output_tokens: 8 } }));
`;
  writeFileSync(mockPath, code, "utf8");
  if (process.platform !== "win32") {
    chmodSync(mockPath, 0o755);
  }
  return mockPath;
}

async function resolveCodexForDirectCheck(installDir, explicitBin) {
  if (explicitBin) {
    return { command: explicitBin, prefixArgs: [] };
  }
  const codexBinModule = path.join(installDir, "src", "codex-bin.js");
  if (existsSync(codexBinModule)) {
    const { resolveCodexCommand } = await import(pathToFileURL(codexBinModule).href);
    return resolveCodexCommand();
  }
  return { command: "codex", prefixArgs: [] };
}

async function main() {
  const opts = parseArgs(process.argv.slice(2));
  const entryScript = path.join(opts.installDir, "src", "index.js");
  const pkgJsonPath = path.join(opts.installDir, "package.json");

  console.log("=== Antigravity Codex MCP + --yolo Verification ===");
  console.log(`Install dir : ${opts.installDir}`);
  console.log(`Config dir  : ${opts.configDir}`);
  console.log(`Mode        : ${opts.mock ? "mock" : opts.skipLive ? "skip-live" : "live"}`);

  // 1. Check installed repo & UI bundle
  assert.ok(existsSync(entryScript), `MCP server entry not found: ${entryScript}`);
  assert.ok(existsSync(pkgJsonPath), `package.json not found: ${pkgJsonPath}`);
  const consoleHtml = path.join(opts.installDir, "dist", "console.html");
  assert.ok(existsSync(consoleHtml), `dist/console.html not found. Run 'npm run build:ui' in ${opts.installDir}`);
  console.log("[PASS] 1/4 antigravity-codex-mcp installation & dist/console.html verified");

  // 2. Check ~/.gemini/config/mcp_config.json (skip hard failure only if --mock and file absent)
  const mcpConfigPath = path.join(opts.configDir, "mcp_config.json");
  if (existsSync(mcpConfigPath)) {
    const cfg = JSON.parse(readFileSync(mcpConfigPath, "utf8"));
    const codexCfg = cfg?.mcpServers?.codex;
    assert.ok(codexCfg, `mcpServers.codex not found in ${mcpConfigPath}`);
    assert.equal(
      codexCfg.env?.CODEX_MCP_DEFAULT_SANDBOX,
      "danger-full-access",
      `Expected CODEX_MCP_DEFAULT_SANDBOX='danger-full-access', got '${codexCfg.env?.CODEX_MCP_DEFAULT_SANDBOX}'`,
    );
    assert.equal(
      codexCfg.env?.CODEX_MCP_APPROVAL_POLICY,
      "never",
      `Expected CODEX_MCP_APPROVAL_POLICY='never', got '${codexCfg.env?.CODEX_MCP_APPROVAL_POLICY}'`,
    );
    console.log("[PASS] 2/4 Antigravity mcp_config.json verified (danger-full-access + approval_policy=never)");
  } else if (opts.mock) {
    console.log(`[SKIP] 2/4 ${mcpConfigPath} not present (mock mode)`);
  } else {
    throw new Error(`Antigravity MCP config not found: ${mcpConfigPath}. Run setup_windows.ps1 first.`);
  }

  // 3. Check Codex CLI & --yolo flag support (and live direct invocation unless --mock/--skip-live)
  const tempWorkDir = mkdtempSync(path.join(os.tmpdir(), "codex-yolo-test-"));
  const tempStateFile = path.join(tempWorkDir, "state.json");

  try {
    if (!opts.mock) {
      const codex = await resolveCodexForDirectCheck(opts.installDir, opts.codexBin);
      const verRes = runCommand(codex.command, [...codex.prefixArgs, "--version"], { timeout: 15_000 });
      if (verRes.status !== 0) {
        throw new Error(`Failed to run '${codex.command} --version': ${verRes.stderr || verRes.error?.message}`);
      }
      const yoloVerRes = runCommand(codex.command, [...codex.prefixArgs, "exec", "--yolo", "--version"], {
        timeout: 15_000,
      });
      if (yoloVerRes.status !== 0) {
        throw new Error(`Codex CLI rejected 'exec --yolo': ${yoloVerRes.stderr || yoloVerRes.stdout}`);
      }
      console.log(
        `[PASS] 3/4 Codex CLI detected (${verRes.stdout.trim()}); 'codex exec --yolo' flag accepted`,
      );

      if (!opts.skipLive) {
        const loginRes = runCommand(codex.command, [...codex.prefixArgs, "login", "status"], { timeout: 15_000 });
        const loginText = `${loginRes.stdout || ""}${loginRes.stderr || ""}`.trim();
        if (loginRes.status !== 0 || /Not logged in/i.test(loginText)) {
          throw new Error(
            `Codex CLI is not logged in (${loginText || "no output"}). Run 'codex login' first to authenticate your ChatGPT account.`,
          );
        }
        console.log(`       Codex auth status: ${loginText}`);

        console.log("       Running live direct check: codex exec --yolo ...");
        const directRes = runCommand(
          codex.command,
          [
            ...codex.prefixArgs,
            "exec",
            "--yolo",
            "--skip-git-repo-check",
            "--ephemeral",
            "-C",
            tempWorkDir,
            "Reply with ONLY the exact token YOLO_DIRECT_OK and nothing else.",
          ],
          { timeout: 120_000 },
        );
        if (directRes.status !== 0) {
          throw new Error(`Direct 'codex exec --yolo' failed (code ${directRes.status}): ${directRes.stderr || directRes.stdout}`);
        }
        assert.match(
          `${directRes.stdout}\n${directRes.stderr}`,
          /YOLO_DIRECT_OK/,
          `Expected YOLO_DIRECT_OK in output, got: ${directRes.stdout}`,
        );
        console.log("[PASS] 3b/4 Direct 'codex exec --yolo' live call succeeded (YOLO_DIRECT_OK)");
      }
    } else {
      console.log("[SKIP] 3/4 Direct live Codex CLI call skipped (--mock mode)");
    }

    // 4. Test antigravity-codex-mcp Stdio MCP server handshake & codex_start (yolo-equivalent defaults)
    const req = createRequire(pkgJsonPath);
    const { Client } = req("@modelcontextprotocol/sdk/client/index.js");
    const { StdioClientTransport } = req("@modelcontextprotocol/sdk/client/stdio.js");

    const env = {
      ...process.env,
      CODEX_MCP_DEFAULT_SANDBOX: "danger-full-access",
      CODEX_MCP_APPROVAL_POLICY: "never",
      CODEX_MCP_STATE_FILE: tempStateFile,
    };
    if (opts.mock) {
      env.CODEX_BIN = createMockCodexScript(tempWorkDir);
    } else if (opts.codexBin) {
      env.CODEX_BIN = opts.codexBin;
    }

    const transport = new StdioClientTransport({
      command: process.execPath,
      args: [entryScript],
      cwd: opts.installDir,
      env,
      stderr: "pipe",
    });

    const client = new Client(
      { name: "cfd-codex-yolo-verifier", version: "1.0.0" },
      { capabilities: {} },
    );

    try {
      await client.connect(transport);
      const { tools } = await client.listTools();
      const toolNames = tools.map((t) => t.name);
      for (const expected of ["codex_console", "codex_start", "codex_resume", "codex_wait", "codex_review"]) {
        assert.ok(toolNames.includes(expected), `Expected MCP tool '${expected}' in listTools`);
      }

      if (!opts.skipLive || opts.mock) {
        console.log("       Calling MCP tool 'codex_start' with default yolo-equivalent settings...");
        let startRes = parseMcpToolJson(
          await client.callTool({
            name: "codex_start",
            arguments: {
              cwd: tempWorkDir,
              ephemeral: true,
              wait_sec: 90,
              prompt: "Reply with ONLY the exact token MCP_YOLO_OK and nothing else.",
            },
          }),
        );
        if (startRes.status === "running" && startRes.job_id) {
          startRes = parseMcpToolJson(
            await client.callTool({
              name: "codex_wait",
              arguments: { job_id: startRes.job_id, wait_sec: 90 },
            }),
          );
        }
        assert.equal(startRes.status, "completed", `codex_start did not complete: ${JSON.stringify(startRes)}`);
        assert.equal(startRes.sandbox, "danger-full-access", `Expected danger-full-access, got ${startRes.sandbox}`);
        assert.match(startRes.final_message, /MCP_YOLO_OK/);

        if (opts.mock) {
          const parsed = JSON.parse(startRes.final_message);
          assert.equal(parsed.hasFullAccess, true, "Mock Codex did not receive -s danger-full-access");
          assert.equal(parsed.hasApprovalNever, true, 'Mock Codex did not receive -c approval_policy="never"');
          console.log(`       Verified spawned CLI args: codex ${parsed.args.join(" ")}`);
        }
        console.log(
          `[PASS] 4/4 MCP stdio 'codex_start' verified (${tools.length} tools, sandbox=${startRes.sandbox}, thread_id=${startRes.thread_id})`,
        );
      } else {
        console.log(`[PASS] 4/4 MCP stdio handshake verified (${tools.length} tools; live codex_start skipped)`);
      }
    } finally {
      await client.close().catch(() => {});
    }

    console.log("\nALL CHECKS PASSED.");
  } finally {
    rmSync(tempWorkDir, { recursive: true, force: true });
  }
}

main().catch((err) => {
  console.error("\n[FAIL]", err?.message || err);
  process.exit(1);
});

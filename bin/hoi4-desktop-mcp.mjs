#!/usr/bin/env node
import { spawnPythonMcp } from "./hoi4-ai-modding-skills.mjs";

spawnPythonMcp("hoi4_desktop_mcp.py", process.argv.slice(2));

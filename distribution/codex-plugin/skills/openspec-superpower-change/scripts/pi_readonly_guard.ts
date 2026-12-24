/**
 * Pi 1.10.0 L0 Read-Only Guard Extension for Governed Autoloop Reviews.
 *
 * Enforces read-only parity with `agy-readonly-review` / `readonly-review-guard.sh`:
 *   - Tool allowlist: strictly `read` only (denies write/edit/bash/grep/find/ls/etc.).
 *   - Path allowlist: every path argument must resolve via realpathSync strictly inside
 *     one of the authorized directories in `GOV_PI_ALLOWED_ROOTS` (JSON array).
 *   - Defeats `@/etc/hosts` leading-`@` prefix, `~user` expansion, `../` traversal,
 *     sibling prefix collision (`/tmp/ws-evil` vs `/tmp/ws`), symlink escape, and
 *     multi-key parameter smuggling.
 *
 * Fail-closed: missing or invalid `GOV_PI_ALLOWED_ROOTS` denies every tool call.
 *
 * @author elvis
 */

import { lstatSync, realpathSync } from "node:fs";
import { homedir } from "node:os";
import path from "node:path";
import type { ExtensionAPI } from "@earendil-works/pi-coding-agent";

const PATH_KEYS = ["path", "file_path", "filePath", "Path", "AbsolutePath", "TargetFile"] as const;

export interface GuardBlockResult {
	block: true;
	reason: string;
}

function block(reason: string): GuardBlockResult {
	return { block: true, reason: `BLOCKED (pi-readonly-guard): ${reason}` };
}

/**
 * Resolve a raw POSIX path left-to-right WITHOUT pre-folding `..` lexically via `path.resolve()`.
 * Every existing path segment is canonicalized via `realpathSync` BEFORE evaluating any subsequent `..`,
 * defeating `<ws>/dir_link/../outside` symlink+parent escapes and dangling symlinks.
 */
function resolvePosixSymlinkSafe(rawTarget: string, baseCwd: string): string {
	const realBase = realpathSync(baseCwd);
	const isAbs = path.isAbsolute(rawTarget);
	let cur = isAbs ? path.sep : realBase;
	const relPart = isAbs ? rawTarget.slice(path.sep.length) : rawTarget;
	const segments = relPart.split("/");
	const missingTail: string[] = [];

	for (const seg of segments) {
		if (seg === "" || seg === ".") {
			continue;
		}
		if (seg === "..") {
			if (missingTail.length > 0) {
				throw new Error("parent traversal '..' after non-existent path component is not allowed");
			}
			cur = path.dirname(cur);
			continue;
		}
		if (missingTail.length > 0) {
			missingTail.push(seg);
			continue;
		}
		const nextPath = cur === path.sep ? path.sep + seg : cur + path.sep + seg;
		try {
			cur = realpathSync(nextPath);
		} catch (err: unknown) {
			const code = err && typeof err === "object" && "code" in err ? (err as { code?: string }).code : undefined;
			if (code === "ENOENT") {
				let isDanglingSymlink = false;
				try {
					isDanglingSymlink = lstatSync(nextPath).isSymbolicLink();
				} catch {
					isDanglingSymlink = false;
				}
				if (isDanglingSymlink) {
					throw new Error(`dangling symlink is not allowed: '${nextPath}'`);
				}
				missingTail.push(seg);
			} else {
				throw err;
			}
		}
	}

	return missingTail.length > 0 ? path.join(cur, ...missingTail) : cur;
}

function parseAllowedRoots(env: NodeJS.ProcessEnv): string[] | null {
	const raw = (env.GOV_PI_ALLOWED_ROOTS ?? "").trim();
	if (!raw) return null;
	let parsed: unknown;
	try {
		parsed = JSON.parse(raw);
	} catch {
		return null;
	}
	if (!Array.isArray(parsed) || parsed.length === 0) return null;
	const roots: string[] = [];
	const fallbackCwd = process.cwd();
	for (const entry of parsed) {
		if (typeof entry !== "string" || !entry.trim() || entry.includes("\0")) return null;
		let resolved: string;
		try {
			resolved = resolvePosixSymlinkSafe(entry.trim(), fallbackCwd);
		} catch {
			return null;
		}
		if (!roots.includes(resolved)) {
			roots.push(resolved);
		}
	}
	return roots.length > 0 ? roots : null;
}

function isWithinRoot(candidate: string, root: string): boolean {
	if (candidate === root) return true;
	if (root === path.sep) return candidate.startsWith(path.sep);
	return candidate.startsWith(root + path.sep);
}

export function evaluateToolCall(
	toolName: string,
	input: Record<string, unknown> | undefined,
	cwd: string,
	env: NodeJS.ProcessEnv = process.env,
): GuardBlockResult | undefined {
	const allowedRoots = parseAllowedRoots(env);
	if (!allowedRoots) {
		return block("GOV_PI_ALLOWED_ROOTS is missing, empty, or invalid");
	}

	if (toolName !== "read") {
		return block(`tool '${toolName}' is not allowed in read-only review (only 'read' is permitted)`);
	}

	if (!input || typeof input !== "object") {
		return block("missing tool input object for 'read'");
	}

	const rawPaths: string[] = [];
	for (const key of PATH_KEYS) {
		if (!(key in input) || input[key] === undefined || input[key] === null) continue;
		const val = input[key];
		if (typeof val !== "string") {
			return block(`non-string path argument for key '${key}'`);
		}
		rawPaths.push(val);
	}

	if (rawPaths.length === 0) {
		return block("missing path argument for 'read'");
	}

	let baseCwd: string;
	try {
		baseCwd = cwd && cwd.trim() ? realpathSync(cwd) : realpathSync(process.cwd());
	} catch (err) {
		return block(`failed to canonicalize cwd '${cwd}': ${String(err)}`);
	}
	const home = homedir();
	const resolvedTargets = new Set<string>();

	for (const rawVal of rawPaths) {
		if (rawVal.includes("\0")) {
			return block("path contains NUL byte");
		}
		if (!rawVal || rawVal !== rawVal.trim()) {
			return block(`empty or leading/trailing whitespace path argument is not allowed: '${rawVal}'`);
		}
		// Reject multiple leading '@' or '@ ' to prevent parser divergence from Pi's built-in read tool,
		// which strips at most a single leading '@'.
		if (rawVal.startsWith("@@") || /^@\s/.test(rawVal)) {
			return block(`ambiguous '@' prefix is not allowed: '${rawVal}'`);
		}
		const cleaned = rawVal.startsWith("@") ? rawVal.slice(1) : rawVal;
		if (!cleaned || cleaned !== cleaned.trim()) {
			return block(`empty or whitespace-padded path after stripping '@' prefix: '${rawVal}'`);
		}
		// Reject ~user or non-POSIX ~\\ syntax explicitly.
		if (cleaned.startsWith("~") && cleaned !== "~" && !cleaned.startsWith("~/")) {
			return block(`tilde-user path is not allowed: '${rawVal}'`);
		}
		let expanded = cleaned;
		if (expanded === "~") {
			expanded = home;
		} else if (expanded.startsWith("~/")) {
			// Concatenate raw POSIX string WITHOUT path.join() so Node path.normalize()
			// cannot lexically fold `<ws>/dir_link/..` before resolvePosixSymlinkSafe().
			const homeBase = home === path.sep ? "" : home.replace(/\/+$/, "");
			expanded = `${homeBase}${path.sep}${expanded.slice(2)}`;
		}

		let resolved: string;
		try {
			resolved = resolvePosixSymlinkSafe(expanded, baseCwd);
		} catch (err) {
			return block(`failed to canonicalize path '${rawVal}': ${String(err)}`);
		}

		const allowed = allowedRoots.some((root) => isWithinRoot(resolved, root));
		if (!allowed) {
			return block(`path '${rawVal}' resolves outside GOV_PI_ALLOWED_ROOTS (${resolved})`);
		}
		resolvedTargets.add(resolved);
	}

	if (resolvedTargets.size > 1) {
		return block("conflicting multi-key path arguments");
	}

	return undefined;
}

export default function piReadonlyGuardExtension(pi: ExtensionAPI) {
	pi.on("tool_call", (event, ctx) => {
		return evaluateToolCall(
			event.toolName,
			event.input as Record<string, unknown> | undefined,
			ctx.cwd,
		);
	});
}

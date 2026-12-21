/// <reference lib="deno.ns" />
// Gridlock passes an already-created plugin resource directory and a Rust target.
const [outDir, target] = Deno.args;
if (!outDir || !target || !outDir.replaceAll("\\", "/").endsWith("/io.mef.discord.sdPlugin")) Deno.exit(1);
if (target !== "x86_64-unknown-linux-gnu") {
	await Deno.remove(outDir, { recursive: true });
	Deno.exit(0);
}

// Isolate the nested Cargo build from the host's target directory lock.
const result = await new Deno.Command("python3", {
	args: ["package.py", "--bundle-only", outDir],
	env: { CARGO_TARGET_DIR: Deno.cwd() + "/target" },
}).spawn().status;
Deno.exit(result.code);

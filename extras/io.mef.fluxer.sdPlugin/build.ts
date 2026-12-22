/// <reference lib="deno.ns" />
const [out, target] = Deno.args;
if (!out?.endsWith("/io.mef.fluxer.sdPlugin")) Deno.exit(1);
if (!target.includes("-linux-")) {
  await Deno.remove(out, { recursive: true });
} else {
  // Package only runtime files, even when tests have populated local caches.
  const files = [
    "account.py",
    "deck.py",
    "flux.py",
    "shortcuts.py",
    "manifest.json",
    "icons",
    "propertyInspector",
  ];
  const copy = await new Deno.Command("cp", {
    args: ["-R", ...files.map((file) => "assets/" + file), out],
  }).output();
  if (!copy.success) throw new Error(new TextDecoder().decode(copy.stderr));
}

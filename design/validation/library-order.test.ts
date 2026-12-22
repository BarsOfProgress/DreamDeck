/// <reference lib="deno.ns" />
import { libraryOrder, moveGroup } from "../../src/lib/libraryOrder.ts";

function expect(actual: string[], expected: string[]) {
	if (JSON.stringify(actual) !== JSON.stringify(expected)) throw new Error(`Expected ${expected}, got ${actual}`);
}

Deno.test("first launch retains the default order", () => {
	expect(libraryOrder(["Fluxer", "Discord", "Gridlock"], [], "Gridlock"), ["Gridlock", "Discord", "Fluxer"]);
});

Deno.test("moving a header in either direction preserves intervening groups", () => {
	const start = ["Gridlock", "Discord", "Fluxer", "Recorder"];
	const first = moveGroup(start, "Recorder", "Gridlock", false);
	expect(first, ["Recorder", "Gridlock", "Discord", "Fluxer"]);
	expect(moveGroup(first, "Recorder", "Fluxer", true), start);
	expect(moveGroup(start, "Discord", "Discord", true), start);
});

Deno.test("missing and duplicate entries are ignored and new plugins follow saved groups", () => {
	expect(libraryOrder(["Gridlock", "Fluxer", "Discord"], ["Fluxer", "Removed", "Fluxer", "Gridlock"], "Gridlock"), ["Fluxer", "Gridlock", "Discord"]);
});

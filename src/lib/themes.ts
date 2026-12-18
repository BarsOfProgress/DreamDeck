import catalogue from "./themes.json";
import { writable } from "svelte/store";
import { invoke } from "@tauri-apps/api/core";
import { listen } from "@tauri-apps/api/event";

export const themes: Record<string, typeof catalogue.Graphite> = catalogue;
export const currentTheme = writable("Graphite");

export function applyTheme(name: string) {
	if (!Object.hasOwn(themes, name)) name = "Graphite";
	const theme = themes[name];
	const root = document.documentElement;
	root.style.colorScheme = theme.mode;
	root.dataset.mode = theme.mode;
	root.dataset.theme = name;
	for (const [key, value] of Object.entries(theme)) root.style.setProperty("--deck-" + key, value);
	currentTheme.set(name);
}

export async function loadTheme() {
	const unsubscribe = await listen<string>("theme-changed", ({ payload }) => applyTheme(payload));
	const { theme } = await invoke<{ theme: string }>("get_settings");
	applyTheme(theme);
	return unsubscribe;
}

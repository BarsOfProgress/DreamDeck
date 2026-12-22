<script lang="ts">
	import type { Action } from "$lib/Action";

	import Stack from "phosphor-svelte/lib/Stack";
	import ToggleLeft from "phosphor-svelte/lib/ToggleLeft";
	import TerminalWindow from "phosphor-svelte/lib/TerminalWindow";
	import Globe from "phosphor-svelte/lib/Globe";
	import Keyboard from "phosphor-svelte/lib/Keyboard";
	import Swap from "phosphor-svelte/lib/Swap";
	import Sun from "phosphor-svelte/lib/Sun";
	import SquaresFour from "phosphor-svelte/lib/SquaresFour";
	import ListBullets from "phosphor-svelte/lib/ListBullets";
	import CaretDown from "phosphor-svelte/lib/CaretDown";
	import MagnifyingGlass from "phosphor-svelte/lib/MagnifyingGlass";

	import { t } from "$lib/i18n";
	import { actionPreview } from "$lib/dragPreview";
	import { getWebserverUrl } from "$lib/ports";
	import { copiedItem } from "$lib/propertyInspector";
	import { libraryOrder, moveGroup } from "$lib/libraryOrder";
	import { localisations, settings } from "$lib/settings";
	import { PRODUCT_NAME } from "$lib/singletons";

	import { invoke } from "@tauri-apps/api/core";

	const glyphs: Record<string, typeof Stack> = {
		"opendeck.multiaction": Stack,
		"opendeck.toggleaction": ToggleLeft,
		"com.amansprojects.starterpack.runcommand": TerminalWindow,
		"com.amansprojects.starterpack.openurl": Globe,
		"com.amansprojects.starterpack.inputsimulation": Keyboard,
		"com.amansprojects.starterpack.switchprofile": Swap,
		"com.amansprojects.starterpack.devicebrightness": Sun,
	};
	let library: HTMLDivElement;
	function toggleCategories() {
		const expand = !library.querySelector("details[open]");
		for (const group of library.querySelectorAll("details")) group.open = expand;
	}

	let categories: { [name: string]: { icon?: string; actions: Action[] } } = {};
	let plugins: any[] = [];
	export async function reload() {
		categories = await invoke("get_categories");
		plugins = await invoke("list_plugins");
	}
	reload();

	$: order = libraryOrder(Object.keys(categories), $settings?.plugin_order ?? [], PRODUCT_NAME);
	let dragging: string | null = null;
	let marker: { name: string; after: boolean } | null = null;

	function move(source: string, target: string, after: boolean) {
		const next = moveGroup(order, source, target, after);
		if ($settings && next.some((name, i) => name !== order[i])) $settings.plugin_order = next;
	}

	function startDrag(event: DragEvent, name: string) {
		if (!event.dataTransfer) return;
		dragging = name;
		event.dataTransfer.effectAllowed = "move";
		event.dataTransfer.setData("application/x-gridlock-group", name);
		actionPreview(event);
	}

	function endDrag() {
		dragging = null;
		marker = null;
	}

	function position(event: DragEvent) {
		if (dragging === null || !event.dataTransfer) return;
		event.preventDefault();
		event.dataTransfer.dropEffect = "move";
		const bounds = library.getBoundingClientRect();
		if (event.clientY < bounds.top + 24) library.scrollTop -= 14;
		if (event.clientY > bounds.bottom - 24) library.scrollTop += 14;
		const groups = library.querySelectorAll("details");
		for (const [index, group] of groups.entries()) {
			const rect = group.getBoundingClientRect();
			if (event.clientY <= rect.bottom || index === groups.length - 1) {
				marker = { name: filteredCategories[index][0], after: event.clientY >= rect.top + rect.height / 2 };
				break;
			}
		}
	}

	function drop(event: DragEvent) {
		if (dragging === null) return;
		event.preventDefault();
		if (marker) move(dragging, marker.name, marker.after);
		endDrag();
	}

	function moveByKeyboard(event: KeyboardEvent, index: number) {
		if (!event.altKey || !["ArrowUp", "ArrowDown"].includes(event.key)) return;
		event.preventDefault();
		const down = event.key === "ArrowDown";
		const neighbor = filteredCategories[index + (down ? 1 : -1)];
		if (neighbor) move(filteredCategories[index][0], neighbor[0], down);
	}

	let query: string = "";
	let filteredCategories: [string, { icon?: string; actions: Action[] }][] = [];
	$: {
		let lowerCaseQuery = query.toLowerCase().trim();
		filteredCategories = order
			.map((categoryName): [string, { icon?: string; actions: Action[] }] => {
				let { icon, actions } = categories[categoryName];
				if (!categoryName.toLowerCase().includes(lowerCaseQuery)) {
					actions = actions.filter((action) => ($localisations?.[action.plugin]?.[action.uuid]?.Name ?? action.name).toLowerCase().includes(lowerCaseQuery));
				}
				return [categoryName, { icon, actions }];
			})
			.filter(([_, { actions }]) => actions.length > 0);
	}

	function handleListKeydown(event: KeyboardEvent) {
		if (!["ArrowUp", "ArrowDown", "Home", "End"].includes(event.key)) return;
		const list = event.currentTarget as HTMLElement;
		const items = Array.from(list.querySelectorAll("[role='option']"));
		const currentIndex = items.indexOf(event.target as Element);
		if (currentIndex == -1) return;

		event.preventDefault();

		let newIndex = currentIndex;
		switch (event.key) {
			case "ArrowDown":
				newIndex = Math.min(currentIndex + 1, items.length - 1);
				break;
			case "ArrowUp":
				newIndex = Math.max(currentIndex - 1, 0);
				break;
			case "Home":
				newIndex = 0;
				break;
			case "End":
				newIndex = items.length - 1;
				break;
		}

		if (newIndex == currentIndex) return;
		(items[currentIndex] as HTMLElement).tabIndex = -1;
		(items[newIndex] as HTMLElement).tabIndex = 0;
		(items[newIndex] as HTMLElement).focus();
	}

	function handleListFocusin(event: FocusEvent) {
		const list = event.currentTarget as HTMLElement;
		const items = Array.from(list.querySelectorAll("[role='option']"));
		const index = items.indexOf(event.target as Element);
		if (index == -1) return;
		for (let i = 0; i < items.length; i++) {
			(items[i] as HTMLElement).tabIndex = i == index ? 0 : -1;
		}
	}
</script>

<div class="library flex flex-col w-[32%] shrink-0 h-full">
	<div class="flex items-center h-[50px] shrink-0 px-4 gap-3 bg-[var(--deck-header)]">
		<label class="flex items-center grow min-w-0 h-[25px] px-2 gap-2 bg-[var(--deck-field)] rounded-sm text-neutral-400 focus-within:ring-1">
			<MagnifyingGlass size="15" />
			<input
				bind:value={query}
				class="min-w-0 w-full text-[var(--deck-text)]"
				aria-label={$t("action_list.search_placeholder")}
				placeholder={$t("action_list.search_placeholder")}
				type="search"
				spellcheck="false"
			/>
		</label>
		<button class="hover:text-neutral-100" on:click={toggleCategories} title={$t("action_list.toggle")} aria-label={$t("action_list.toggle")}
			><ListBullets size="19" /></button
		>
	</div>

	<span id="action-list-hint" class="sr-only">{$t("action_list.hint")}</span>
	<div
		bind:this={library}
		class="grow overflow-auto select-none"
		role="group"
		on:dragover={position}
		on:drop={drop}
		on:dragleave={(event) => {
			if (!(event.relatedTarget instanceof Node && library.contains(event.relatedTarget))) marker = null;
		}}
	>
		{#each filteredCategories as [name, { icon, actions }], index (name)}
			{@const owner = actions[0].plugin}
			{@const plugin = categories[name].actions.every((action) => action.plugin === owner) && plugins.find((entry) => entry.id === owner)}
			{@const artwork = plugin?.icon || icon}
			<details open={query.trim().length > 0} class:before={marker?.name === name && !marker.after} class:after={marker?.name === name && marker.after}>
				<summary
					draggable="true"
					class:dragging={dragging === name}
					title={$t("action_list.reorder")}
					on:dragstart={(event) => startDrag(event, name)}
					on:dragend={endDrag}
					on:keydown={(event) => moveByKeyboard(event, index)}
				>
					<span class="arrow"><CaretDown size="13" weight="bold" /></span>
					{#if artwork}
						<img
							src={artwork.startsWith("opendeck/") ? artwork.replace("opendeck", "") : getWebserverUrl(artwork)}
							alt=""
							draggable="false"
							class="object-contain size-6 rounded-sm"
						/>
					{:else}
						<SquaresFour size="23" color="var(--deck-accent)" weight="fill" />
					{/if}
					<span>{name}</span>
				</summary>
				<div role="listbox" aria-label={name} aria-describedby="action-list-hint" tabindex="-1" on:keydown={handleListKeydown} on:focusin={handleListFocusin}>
					{#each actions as action, i}
						<div
							class="cursor-grab active:cursor-grabbing"
							draggable="true"
							title={$localisations?.[action.plugin]?.[action.uuid]?.Tooltip ?? action.tooltip}
							role="option"
							aria-selected="false"
							tabindex={i == 0 ? 0 : -1}
							aria-label={$localisations?.[action.plugin]?.[action.uuid]?.Name ?? action.name}
							on:dragstart={(event) => {
								if (!event.dataTransfer) return;
								event.dataTransfer.effectAllowed = "copy";
								event.dataTransfer.setData("action", JSON.stringify(action));
								actionPreview(event);
							}}
							on:keydown={(event) => {
								if ((event.ctrlKey || event.metaKey) && event.key == "c") {
									copiedItem.set({ type: "action", action });
								}
							}}
						>
							{#if Object.hasOwn(glyphs, action.uuid)}
								<svelte:component this={glyphs[action.uuid]} size="21" />
							{:else}
								<img
									src={!action.icon.startsWith("opendeck/") ? getWebserverUrl(action.icon) : action.icon.replace("opendeck", "")}
									alt=""
									class="size-5 object-contain grayscale pointer-events-none"
								/>
							{/if}
							<span>{$localisations?.[action.plugin]?.[action.uuid]?.Name ?? action.name}</span>
						</div>
					{/each}
				</div>
			</details>
		{/each}
	</div>
	<footer class="flex justify-end items-center h-10 shrink-0 px-4 bg-[var(--deck-header)]"><slot /></footer>
</div>

<style>
	.library {
		background: var(--deck-panel);
		color: var(--deck-muted);
		border-left: 1px solid var(--deck-line);
		font-size: 13px;
		scrollbar-color: var(--color-neutral-500) var(--deck-header);
		scrollbar-width: thin;
	}
	summary,
	[role="option"] {
		display: grid;
		align-items: center;
		grid-template-columns: 34px 32px minmax(0, 1fr);
		padding-right: 10px;
		min-height: 40px;
		overflow-wrap: anywhere;
	}
	summary {
		min-height: 50px;
		border-top: 1px solid var(--deck-line);
		background: var(--deck-header);
		color: var(--deck-text);
		font-weight: bold;
		list-style: none;
	}
	details {
		position: relative;
	}
	details.before::before,
	details.after::after {
		content: "";
		position: absolute;
		z-index: 1;
		inset-inline: 4px;
		height: 3px;
		border-radius: 2px;
		background: var(--deck-accent);
		pointer-events: none;
	}
	details.before::before {
		top: 0;
	}
	details.after::after {
		bottom: 0;
	}
	summary {
		cursor: grab;
	}
	summary.dragging {
		opacity: 0.6;
	}
	summary::-webkit-details-marker {
		display: none;
	}
	.arrow {
		justify-self: center;
		color: var(--deck-muted);
	}
	details:not([open]) .arrow {
		transform: rotate(-90deg);
	}
	[role="option"]::before {
		content: "";
	}
	summary:hover,
	[role="option"]:hover {
		background: var(--color-neutral-600);
		color: var(--deck-text);
	}
</style>

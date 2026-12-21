<script lang="ts">
	import { t } from "$lib/i18n";

	export let percent: number;

	const storageKey = "gridlock.inspectorPercent";
	const minimum = 18;
	const maximum = 70;
	const clamp = (value: number) => Math.min(maximum, Math.max(minimum, value));

	let divider: HTMLDivElement;
	let drag: { pointer: number; y: number; initial: number; height: number } | null = null;

	const saved = localStorage.getItem(storageKey) ?? localStorage.getItem("dreamdeck.inspectorPercent");
	if (saved && Number.isFinite(Number(saved))) percent = clamp(Number(saved));

	function save() {
		localStorage.setItem(storageKey, String(percent));
	}

	function start(event: PointerEvent) {
		if (drag || event.button !== 0 || !event.isPrimary) return;
		divider.setPointerCapture(event.pointerId);
		drag = { pointer: event.pointerId, y: event.clientY, initial: percent, height: divider.parentElement!.clientHeight };
	}

	function move(event: PointerEvent) {
		if (drag?.pointer !== event.pointerId) return;
		percent = clamp(drag.initial + (100 * (drag.y - event.clientY)) / drag.height);
	}

	function finish(event: PointerEvent) {
		if (drag?.pointer !== event.pointerId) return;
		drag = null;
		save();
	}

	function reset() {
		percent = 40;
		save();
	}

	function keydown(event: KeyboardEvent) {
		switch (event.key) {
			case "ArrowUp":
				percent = clamp(percent + 2);
				break;
			case "ArrowDown":
				percent = clamp(percent - 2);
				break;
			case "Home":
				percent = maximum;
				break;
			case "End":
				percent = minimum;
				break;
			case "Enter":
				reset();
				break;
			default:
				return;
		}
		event.preventDefault();
		save();
	}
</script>

<!-- A focusable ARIA separator is a keyboard-operated window splitter. -->
<!-- svelte-ignore a11y-no-noninteractive-tabindex a11y-no-noninteractive-element-interactions -->
<div
	bind:this={divider}
	role="separator"
	tabindex="0"
	aria-label={$t("property_inspector.resize")}
	aria-orientation="horizontal"
	aria-valuemin={minimum}
	aria-valuemax={maximum}
	aria-valuenow={Math.round(percent)}
	title={$t("property_inspector.resize")}
	class:dragging={drag !== null}
	on:pointerdown={start}
	on:pointermove={move}
	on:lostpointercapture={finish}
	on:dblclick={reset}
	on:keydown={keydown}
></div>

<style>
	div {
		position: relative;
		flex: 0 0 12px;
		margin: -5px 0;
		cursor: ns-resize;
		touch-action: none;
		user-select: none;
		display: grid;
		place-items: center;
		z-index: 1;
	}
	div::before,
	div::after {
		content: "";
		grid-area: 1 / 1;
		width: 100%;
		height: 2px;
		background: var(--deck-line);
	}
	div::after {
		width: 38px;
		height: 4px;
		border-radius: 3px;
		background: var(--color-neutral-500);
	}
	div:hover::after,
	div:focus-visible::after,
	.dragging::after {
		background: var(--deck-accent);
	}
	.dragging ~ :global(#inspector iframe) {
		pointer-events: none;
	}
</style>

<script lang="ts">
	import { currentTheme, themes } from "$lib/themes";
	import { invoke } from "@tauri-apps/api/core";
	import Check from "phosphor-svelte/lib/Check";

	let filter = "All";
	let error = "";
	let pending = false;
	async function select(name: string) {
		if (pending || name === $currentTheme) return;
		pending = true;
		error = "";
		try {
			await invoke("select_theme", { name });
		} catch (e) {
			error = String(e);
		} finally {
			pending = false;
		}
	}
</script>

<main>
	<header>
		<div class="filters">
			{#each ["All", "Light", "Dark"] as mode}
				<button aria-pressed={mode === filter} on:click={() => (filter = mode)}>{mode}</button>
			{/each}
		</div>
		<button class="reset" on:click={() => select("Graphite")}>Reset to Graphite</button>
	</header>
	{#if error}<p role="alert">{error}</p>{/if}
	<section aria-label="Themes">
		{#each Object.entries(themes) as [name, theme] (name)}
			{#if filter === "All" || filter.toLowerCase() === theme.mode}
				<button class="choice" aria-pressed={$currentTheme === name} on:click={() => select(name)}>
					<span class="sample" aria-hidden="true" style:background={theme.bg} style:--edge={theme.line} style:--ink={theme.muted} style:--tone={theme.accent}>
						<span class="mini">
							{#each Array(10) as _}<i style:background={theme.panel}></i>{/each}
						</span>
						<span class="rail" style:background={theme.panel}>
							<b style:background={theme.field}></b>
							{#each Array(3) as _}<i></i>{/each}
						</span>
					</span>
					<span class="name"
						>{name}{#if $currentTheme === name}<Check size="14" weight="bold" />{/if}</span
					>
				</button>
			{/if}
		{/each}
	</section>
</main>

<style>
	main {
		height: 100vh;
		display: flex;
		flex-direction: column;
		font-size: 13px;
	}
	header {
		display: flex;
		justify-content: space-between;
		align-items: center;
		padding: 13px 20px;
		border-bottom: 1px solid var(--deck-line);
		background: var(--deck-header);
	}
	.filters {
		display: flex;
		gap: 2px;
		padding: 3px;
		background: var(--deck-panel);
		border-radius: 7px;
	}
	.filters button {
		padding: 3px 16px;
		border-radius: 5px;
		color: var(--deck-muted);
	}
	.filters button[aria-pressed="true"] {
		background: var(--deck-field);
		color: var(--deck-text);
		font-weight: 600;
	}
	.reset,
	.choice[aria-pressed="true"] {
		color: var(--deck-accent);
	}
	.reset:hover {
		text-decoration: underline;
	}
	section {
		padding: 16px 20px;
		overflow: auto;
		display: grid;
		grid-template-columns: repeat(auto-fit, minmax(108px, 1fr));
		gap: 13px 16px;
	}
	.choice {
		text-align: left;
		font-size: 12px;
		min-width: 0;
	}
	.sample {
		height: 54px;
		display: flex;
		align-items: center;
		border-radius: 7px;
		overflow: hidden;
		border: 1px solid var(--color-neutral-600);
	}
	.choice:hover .sample {
		outline: 1px solid var(--deck-muted);
	}
	.choice[aria-pressed="true"] .sample {
		outline: 2px solid var(--deck-accent);
		outline-offset: 2px;
	}
	.name {
		margin-top: 5px;
		display: flex;
		justify-content: space-between;
		align-items: center;
		font-weight: 550;
	}
	.mini {
		width: 68%;
		display: grid;
		grid-template-columns: repeat(5, 1fr);
		gap: 3px;
		padding: 0 7%;
	}
	.mini i {
		aspect-ratio: 1;
		border-radius: 28%;
		border: 1px solid var(--ink);
	}
	.mini i:nth-child(3),
	.mini i:nth-child(9) {
		background: var(--tone) !important;
		border-color: var(--tone);
	}
	.rail {
		width: 32%;
		height: 100%;
		border-left: 1px solid var(--edge);
		padding: 6px 5px;
	}
	.rail b,
	.rail i {
		display: block;
		border-radius: 2px;
		height: 7px;
	}
	.rail i {
		background: var(--ink);
		height: 3px;
		margin-top: 6px;
	}
	.rail i:last-child {
		width: 65%;
	}
</style>

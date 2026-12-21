<script lang="ts">
	import ClockClockwise from "phosphor-svelte/lib/ClockClockwise";
	import ClockCounterClockwise from "phosphor-svelte/lib/ClockCounterClockwise";
	import Gear from "phosphor-svelte/lib/Gear";
	import Scroll from "phosphor-svelte/lib/Scroll";
	import X from "phosphor-svelte/lib/X";
	import Tooltip from "./Tooltip.svelte";

	import { t } from "$lib/i18n";
	import { currentTheme } from "$lib/themes";
	import { settings } from "$lib/settings";
	import { PRODUCT_NAME } from "$lib/singletons";

	import { invoke } from "@tauri-apps/api/core";
	import { listen } from "@tauri-apps/api/event";
	import { message } from "@tauri-apps/plugin-dialog";

	let dialog: HTMLDialogElement;
	let page = "general";
	const pages = ["general", "device", "advanced"];
	async function openThemes() {
		try {
			await invoke("open_themes");
			dialog.close();
		} catch (error) {
			await message(String(error));
		}
	}
	let buildInfo: string;
	(async () => (buildInfo = await invoke("get_build_info")))();

	listen("device_brightness", ({ payload }: { payload: { action: string; value: number } }) => {
		if (!$settings) return;
		let value = $settings.brightness;
		switch (payload.action) {
			case "increase":
				value += payload.value;
				break;
			case "decrease":
				value -= payload.value;
				break;
			default:
				value = payload.value;
				break;
		}
		$settings.brightness = Math.max(0, Math.min(100, value));
	});

	async function backupConfig() {
		await message($t("settings.backup_config.prompt"), { title: $t("settings.backup_config.title"), buttons: { ok: $t("dialog.ok") } });
		if (await invoke("backup_config_directory")) {
			await message($t("settings.backup_config.success.prompt"), { title: $t("settings.backup_config.success.title"), buttons: { ok: $t("dialog.ok") } });
		}
	}

	async function restoreConfig() {
		await message($t("settings.restore_config.prompt"), { title: $t("settings.restore_config.title"), buttons: { ok: $t("dialog.ok") } });
		await invoke("restore_config_directory");
	}
</script>

<button
	class="p-1 text-[var(--deck-muted)] hover:text-neutral-100"
	title={$t("settings.button")}
	aria-label={$t("settings.button")}
	on:click={() => {
		page = "general";
		dialog.showModal();
		dialog.focus();
	}}
>
	<Gear size="21" weight="light" />
</button>

<dialog bind:this={dialog} aria-label={$t("settings.button")}>
	<header>
		<h2>{$t("settings.button")}</h2>
		<button aria-label={$t("settings.close")} on:click={() => dialog.close()}><X size="18" /></button>
	</header>
	<nav>
		{#each pages as id}
			<button aria-pressed={page === id} on:click={() => (page = id)}>{$t("settings.group." + id)}</button>
		{/each}
	</nav>
	{#if $settings}
		<section>
			{#if page === "general"}
				<h3>{$t("settings.group.appearance")}</h3>
				<div class="row">
					<label for="settings-language">{$t("settings.language").replace(/:$/, "")}</label>
					<Tooltip>
						{$t("settings.language.tooltip", { PRODUCT_NAME })}
					</Tooltip>
					<div class="select-wrapper">
						<select bind:value={$settings.language} class="w-auto pr-10!" id="settings-language">
							<option value="de">Deutsch</option>
							<option value="en">English</option>
							<option value="es">Español</option>
							<option value="fr">Français</option>
							<option value="pt_BR">Português (Brasil)</option>
							<option value="sv">Svenska</option>
							<option value="uk">Українська</option>
							<option value="zh_CN">中文</option>
							<option value="ja">日本語</option>
							<option value="ko">한국어</option>
						</select>
					</div>
				</div>

				<div class="row">
					<span>{$t("settings.theme")}</span>
					<button on:click={openThemes} aria-label={`${$t("settings.theme")} ${$currentTheme}`}>
						<span class="size-3 rounded-full bg-[var(--deck-accent)]"></span>
						{$currentTheme}
					</button>
				</div>
				<h3>{$t("settings.group.startup")}</h3>
				<div class="row">
					<label for="settings-autolaunch">{$t("settings.autolaunch").replace(/:$/, "")}</label>
					<Tooltip>
						{$t("settings.autolaunch.tooltip.1", { PRODUCT_NAME })}
						{#if buildInfo?.split("</summary>")[0]?.includes("linux")}
							<br />
							{$t("settings.autolaunch.tooltip.2", { PRODUCT_NAME })}
						{/if}
					</Tooltip>
					<input type="checkbox" bind:checked={$settings.autolaunch} id="settings-autolaunch" />
				</div>
				<div class="row" class:opacity-50={!$settings.autolaunch}>
					<label for="settings-start-minimized">{$t("settings.start_minimized").replace(/:$/, "")}</label>
					<input type="checkbox" id="settings-start-minimized" bind:checked={$settings.start_minimized} disabled={!$settings.autolaunch} />
				</div>
				<div class="row">
					<label for="settings-background">{$t("settings.background").replace(/:$/, "")}</label>
					<Tooltip>{$t("settings.background.tooltip", { PRODUCT_NAME })}</Tooltip>
					<input type="checkbox" bind:checked={$settings.background} id="settings-background" />
				</div>
				<div class="row">
					<label for="settings-updatecheck">{$t("settings.updatecheck").replace(/:$/, "")}</label>
					<input type="checkbox" bind:checked={$settings.updatecheck} id="settings-updatecheck" />
				</div>
			{:else if page === "device"}
				<h3>{$t("settings.group.display")}</h3>
				<div class="row">
					<label for="settings-brightness">{$t("settings.brightness").replace(/:$/, "")}</label>
					<span class="ml-auto tabular-nums">{$settings.brightness}%</span><input
						type="range"
						min="0"
						max="100"
						bind:value={$settings.brightness}
						id="settings-brightness"
					/>
				</div>
				<div class="row">
					<label for="settings-sleep_timeout_minutes">{$t("settings.sleep_timeout_minutes").replace(/:$/, "")}</label>
					<Tooltip>{$t("settings.sleep_timeout_minutes.tooltip")}</Tooltip>
					<input
						type="number"
						min="0"
						bind:value={$settings.sleep_timeout_minutes}
						class="w-12 px-1 text-neutral-300 border border-neutral-600 rounded-lg"
						id="settings-sleep_timeout_minutes"
					/>
					<span>{$t("settings.sleep_timeout_minutes.minutes")}</span>
				</div>
				<div class="row">
					<label for="settings-sleep_when_computer_locked">{$t("settings.sleep_when_computer_locked").replace(/:$/, "")}</label>
					<Tooltip>{$t("settings.sleep_when_computer_locked.tooltip")}</Tooltip>
					<input type="checkbox" bind:checked={$settings.sleep_when_computer_locked} id="settings-sleep_when_computer_locked" />
				</div>

				<h3>{$t("settings.group.device")}</h3>
				<div class="row">
					<label for="settings-disableelgato">{$t("settings.disableelgato").replace(/:$/, "")}</label>
					<Tooltip>{$t("settings.disableelgato.tooltip")}</Tooltip>
					<input type="checkbox" bind:checked={$settings.disableelgato} id="settings-disableelgato" />
				</div>
			{:else}
				<h3>{$t("settings.group.plugins")}</h3>
				{#if !buildInfo?.split("</summary>")[0]?.includes("windows")}
					<div class="row">
						<label for="settings-separatewine">{$t("settings.separatewine").replace(/:$/, "")}</label>
						<Tooltip>
							{$t("settings.separatewine.tooltip", { PRODUCT_NAME })}
						</Tooltip>
						<input type="checkbox" bind:checked={$settings.separatewine} id="settings-separatewine" />
					</div>
				{/if}
				<div class="row">
					<label for="settings-developer">{$t("settings.developer").replace(/:$/, "")}</label>
					<Tooltip>
						{$t("settings.developer.tooltip")}
					</Tooltip>
					<input type="checkbox" bind:checked={$settings.developer} id="settings-developer" />
				</div>

				<h3>{$t("settings.group.config")}</h3>
				<div class="actions">
					<button on:click={() => backupConfig()}>
						<ClockCounterClockwise class="mr-1" />
						{$t("settings.backup_config.button")}
					</button>
					<button on:click={() => restoreConfig()}>
						<ClockClockwise class="mr-1" />
						{$t("settings.restore_config.button")}
					</button>
					<button on:click={() => invoke("open_config_directory")}>
						<Gear class="mr-1" />
						{$t("settings.open_config")}
					</button>
					<button on:click={() => invoke("open_log_directory")}>
						<Scroll class="mr-1" />
						{$t("settings.open_logs")}
					</button>
				</div>

				<span class="text-xs text-neutral-400">
					{@html buildInfo}
				</span>
			{/if}
		</section>
	{/if}
</dialog>

<style>
	dialog {
		margin: auto;
		width: min(540px, 94vw);
		height: min(488px, 88vh);
		color: var(--deck-text);
		background: var(--deck-bg);
		border: 1px solid var(--color-neutral-600);
		border-radius: 10px;
		font-size: 14px;
	}
	dialog[open] {
		display: flex;
		flex-direction: column;
	}
	dialog::backdrop {
		background: #0006;
	}
	header,
	nav {
		display: flex;
		align-items: center;
		background: var(--deck-header);
	}
	header {
		padding: 14px 18px 6px 24px;
		justify-content: space-between;
	}
	h2 {
		font-size: 18px;
		font-weight: 600;
	}
	header button {
		padding: 6px;
		border-radius: 5px;
	}
	nav {
		padding: 0 24px;
		gap: 24px;
		border-bottom: 1px solid var(--deck-line);
	}
	nav button {
		padding: 10px 0;
		color: var(--deck-muted);
		border-bottom: 2px solid transparent;
		font-weight: 500;
	}
	nav button[aria-pressed="true"] {
		color: var(--deck-text);
		border-color: var(--deck-accent);
	}
	nav button:hover {
		color: var(--deck-text);
	}
	section {
		overflow: auto;
		padding: 18px 24px;
	}
	h3 {
		font-size: 13px;
		color: var(--deck-muted);
		font-weight: 600;
		margin-bottom: 6px;
	}
	h3:not(:first-child) {
		margin-top: 15px;
		border-top: 1px solid var(--color-neutral-600);
		padding-top: 16px;
	}
	.row {
		display: flex;
		gap: 8px;
		align-items: center;
		min-height: 43px;
	}
	.row :is(.select-wrapper, button, input:not([type="range"])) {
		margin-left: auto;
	}
	.row :is(select, button) {
		width: 184px;
	}
	input[type="checkbox"] {
		width: 17px;
		height: 17px;
		flex-shrink: 0;
	}
	input[type="range"] {
		width: 140px;
	}
	input[type="number"] {
		background: var(--deck-field);
		width: 65px;
		padding: 4px 8px;
	}
	label {
		cursor: pointer;
	}
	.actions {
		display: grid;
		grid-template-columns: 1fr 1fr;
		gap: 10px;
		margin: 14px 0 20px;
	}
	section button {
		display: flex;
		align-items: center;
		gap: 6px;
		background: var(--deck-field);
		border: 1px solid var(--color-neutral-600);
		padding: 5px 10px;
		border-radius: 7px;
	}
	section button:hover,
	header button:hover {
		background: var(--color-neutral-600);
	}
	dialog :focus-visible {
		outline: 2px solid var(--deck-accent);
		outline-offset: 2px;
	}
	section :global(details) {
		overflow-wrap: anywhere;
	}
	section :global(summary) {
		cursor: pointer;
	}
	.row :global(.cursor-help svg) {
		width: 16px;
		height: 16px;
	}
	.row :global(.cursor-help > div) {
		bottom: 10px;
		left: 24px;
		right: 24px;
		width: auto;
		z-index: 2;
		pointer-events: none;
	}
</style>

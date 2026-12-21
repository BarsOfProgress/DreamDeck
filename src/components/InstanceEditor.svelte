<script lang="ts">
	import type { ActionInstance } from "$lib/ActionInstance";

	import { t } from "$lib/i18n";
	import { renderImage, resizeImage } from "$lib/rendererHelper";

	import { invoke } from "@tauri-apps/api/core";
	import { onMount } from "svelte";

	export let instance: ActionInstance;
	export let showEditor: boolean;

	let state: number = 0;
	let bold: boolean;
	let italic: boolean;

	let dialog: HTMLDialogElement;
	let fonts: string[] = [];
	onMount(async () => {
		dialog.showModal();
		fonts = await invoke("get_fonts");
	});

	let fileInput: HTMLInputElement;
	let solidColourInput: HTMLInputElement;
	let backgroundColourInput: HTMLInputElement;

	function adjustImageScale(delta: number) {
		const next = (instance.states[state].image_scale || 100) + delta;
		instance.states[state].image_scale = Math.max(10, Math.min(200, next));
	}

	function handleDrop(event: DragEvent) {
		event.preventDefault();

		const file = event.dataTransfer?.files?.[0];
		if (!file || !file.type.startsWith("image/")) return;
		const reader = new FileReader();

		reader.onload = async () => {
			let result = reader.result?.toString();
			if (result) {
				let resized = await resizeImage(result);
				if (resized) instance.states[state].image_override = resized;
				else instance.states[state].image_override = result;
			}
		};

		reader.readAsDataURL(file);
	}

	function update(instance: ActionInstance, state: number) {
		bold = instance.states[state].style.includes("Bold");
		italic = instance.states[state].style.includes("Italic");
	}
	$: update(instance, state);
	$: invoke("set_state", { context: instance.context, index: state, state: instance.states[state] });

	let canvas: HTMLCanvasElement;
	$: renderImage(canvas, null, instance.states[state], instance.action.states[state]?.image ?? instance.action.icon, false, false, true, false, false, 0);
</script>

<dialog bind:this={dialog} on:close={() => (showEditor = false)} aria-labelledby="editor-title">
	<header>
		<h2 id="editor-title">{$t("key.edit")} · {instance.action.name}</h2>
		<div class="select-wrapper">
			<select class="w-full bg-neutral-600! border-neutral-500!" bind:value={state} aria-label={$t("instance_editor.state")}>
				{#each instance.states as _, i}
					<option value={i}>{$t("instance_editor.state.n", { n: i + 1 })}</option>
				{/each}
			</select>
		</div>
		<button class="close" on:click={() => dialog.close()} aria-label={$t("settings.close")}>✕</button>
	</header>
	<div class="editor-body">
		<div class="artwork">
			<button
				on:click={(event) => {
					if (event.ctrlKey) return;
					fileInput.click();
				}}
				on:dragover={(event) => {
					event.preventDefault();
					if (event.dataTransfer) event.dataTransfer.dropEffect = "copy";
				}}
				on:drop={handleDrop}
				on:contextmenu={(event) => {
					event.preventDefault();
					if (instance.states[state].image_override) instance.states[state].image_override = null;
					// Support further resetting the base image to the manifest value as a migration path
					// for profiles where the base image and user override image were indistinguishable.
					else instance.states[state].image = instance.action.states[state]?.image ?? instance.action.icon;
				}}
				title={$t("instance_editor.image.hint")}
				aria-label={$t("instance_editor.image.hint")}
			>
				<canvas
					bind:this={canvas}
					class="bg-black border border-neutral-600 rounded-xl cursor-pointer"
					width={144}
					height={144}
					style="width: 128px; height: 128px;"
					aria-label={$t("instance_editor.image.n", { n: state + 1 })}
				/>
			</button>
			<div class="flex flex-row items-center justify-center mt-1 space-x-1 text-neutral-300">
				<button
					on:click={() => adjustImageScale(-10)}
					class="w-6 h-6 text-sm bg-neutral-600 hover:bg-neutral-500 transition-colors border border-neutral-500 rounded-md"
					title={$t("instance_editor.image.scale.decrease")}
					aria-label={$t("instance_editor.image.scale.decrease")}
				>
					-
				</button>
				<span class="min-w-12 text-center text-xs tabular-nums">
					{instance.states[state].image_scale || 100}%
				</span>
				<button
					on:click={() => adjustImageScale(10)}
					class="w-6 h-6 text-sm bg-neutral-600 hover:bg-neutral-500 transition-colors border border-neutral-500 rounded-md"
					title={$t("instance_editor.image.scale.increase")}
					aria-label={$t("instance_editor.image.scale.increase")}
				>
					+
				</button>
			</div>
			<button
				on:click={() => backgroundColourInput.click()}
				on:focus={() => {
					if (navigator.userAgent.toLowerCase().includes("mac")) backgroundColourInput.className = "";
				}}
				on:mouseover={() => {
					if (navigator.userAgent.toLowerCase().includes("mac")) backgroundColourInput.className = "";
				}}
				on:blur={() => {
					if (navigator.userAgent.toLowerCase().includes("mac")) backgroundColourInput.className = "absolute invisible w-0 h-0";
				}}
				on:mouseleave={() => {
					if (navigator.userAgent.toLowerCase().includes("mac")) backgroundColourInput.className = "absolute invisible w-0 h-0";
				}}
				class="mt-1 px-0.5 text-sm text-neutral-300 bg-neutral-600 hover:bg-neutral-500 transition-colors border border-neutral-500 rounded-lg"
			>
				{$t("instance_editor.background")}
				<input bind:this={backgroundColourInput} type="color" bind:value={instance.states[state].background_colour} class="absolute invisible w-0 h-0" />
			</button>
			<button
				on:click={() => solidColourInput.click()}
				on:focus={() => {
					if (navigator.userAgent.toLowerCase().includes("mac")) solidColourInput.className = "";
				}}
				on:mouseover={() => {
					if (navigator.userAgent.toLowerCase().includes("mac")) solidColourInput.className = "";
				}}
				on:blur={() => {
					if (navigator.userAgent.toLowerCase().includes("mac")) solidColourInput.className = "absolute invisible w-0 h-0";
				}}
				on:mouseleave={() => {
					if (navigator.userAgent.toLowerCase().includes("mac")) solidColourInput.className = "absolute invisible w-0 h-0";
				}}
				class="mt-1 px-0.5 text-sm text-neutral-300 bg-neutral-600 hover:bg-neutral-500 transition-colors border border-neutral-500 rounded-lg"
			>
				{$t("instance_editor.solid_colour")}
				<input
					bind:this={solidColourInput}
					type="color"
					class="absolute invisible w-0 h-0"
					value="#FFFFFE"
					on:change={() => {
						const canvas = document.createElement("canvas");
						canvas.width = 1;
						canvas.height = 1;
						const context = canvas.getContext("2d");
						if (!context) return;
						context.fillStyle = solidColourInput.value;
						context.fillRect(0, 0, canvas.width, canvas.height);
						instance.states[state].image_override = canvas.toDataURL("image/png");
					}}
				/>
			</button>
		</div>
		<input
			bind:this={fileInput}
			type="file"
			class="hidden"
			accept="image/*"
			on:change={async () => {
				if (!fileInput.files || fileInput.files.length == 0) return;
				const reader = new FileReader();

				reader.onload = async () => {
					let result = reader.result?.toString();
					if (result) {
						let resized = await resizeImage(result);
						if (resized) instance.states[state].image_override = resized;
						else instance.states[state].image_override = result;
					}
				};

				reader.readAsDataURL(fileInput.files[0]);
			}}
		/>

		<div class="fields">
			<div class="flex flex-row items-center space-x-2">
				<label for="editor-text">{$t("instance_editor.text")}</label>
				<textarea
					bind:value={instance.states[state].text_override}
					placeholder={instance.states[state].text}
					rows="1"
					class="w-full px-1 text-neutral-300 bg-neutral-600 border border-neutral-500 rounded-lg resize-none"
					id="editor-text"
				/>
			</div>
			<div class="flex flex-row items-center">
				<label for="editor-colour" class="mr-2">{$t("instance_editor.colour")}</label>
				<input
					type="color"
					bind:value={instance.states[state].colour}
					class="mr-2 px-0.5 bg-neutral-600 border border-neutral-500 rounded-lg"
					id="editor-colour"
				/>
				<label for="editor-show" class="mr-2">{$t("instance_editor.show")}</label>
				<input type="checkbox" bind:checked={instance.states[state].show} class="mr-4 mt-1 scale-125" id="editor-show" />
				<select bind:value={instance.states[state].alignment} class="px-1! py-0.5!" aria-label={$t("instance_editor.alignment")}>
					<option value="top">{$t("instance_editor.alignment.top")}</option>
					<option value="middle">{$t("instance_editor.alignment.middle")}</option>
					<option value="bottom">{$t("instance_editor.alignment.bottom")}</option>
				</select>
			</div>
			<div class="flex flex-row items-center">
				<label for="editor-stroke" class="mr-2">{$t("instance_editor.stroke")}</label>
				<input
					type="color"
					bind:value={instance.states[state].stroke_colour}
					class="mr-2 px-0.5 bg-neutral-600 border border-neutral-500 rounded-lg"
					id="editor-stroke"
				/>
				<label for="editor-outline" class="mr-2">{$t("instance_editor.outline")}</label>
				<input
					type="number"
					bind:value={instance.states[state].stroke_size}
					class="px-0.5 w-14 text-neutral-300 bg-neutral-600 border border-neutral-500 rounded-lg"
					id="editor-outline"
				/>
			</div>
			<div class="flex flex-row items-center">
				<label for="editor-font" class="mr-2">{$t("instance_editor.font")}</label>
				<input
					list="families"
					bind:value={instance.states[state].family}
					placeholder={$t("instance_editor.font.placeholder")}
					class="w-full px-1 text-neutral-300 bg-neutral-600 border border-neutral-500 rounded-lg"
					id="editor-font"
				/>
				<datalist id="families">
					<option value="Liberation Sans">Liberation Sans</option>
					<option value="Archivo Black">Archivo Black</option>
					<option value="Comic Neue">Comic Neue</option>
					<option value="Courier Prime">Courier Prime</option>
					<option value="Tinos">Tinos</option>
					<option value="Anton">Anton</option>
					<option value="Liberation Serif">Liberation Serif</option>
					<option value="Open Sans">Open Sans</option>
					<option value="Fira Sans">Fira Sans</option>
					<option disabled>──────────</option>
					{#each fonts as font}
						<option value={font}>{font}</option>
					{/each}
				</datalist>
			</div>
			<div class="flex flex-row items-center">
				<label for="editor-bold" class="mr-3 font-bold">B</label>
				<input
					type="checkbox"
					bind:checked={bold}
					on:change={() => (instance.states[state].style = bold && italic ? "Bold Italic" : bold ? "Bold" : italic ? "Italic" : "Regular")}
					class="mr-4 mt-1 scale-125"
					id="editor-bold"
				/>
				<label for="editor-italic" class="mr-3 italic">I</label>
				<input
					type="checkbox"
					bind:checked={italic}
					on:change={() => (instance.states[state].style = bold && italic ? "Bold Italic" : bold ? "Bold" : italic ? "Italic" : "Regular")}
					class="mr-4 mt-1 scale-125"
					id="editor-italic"
				/>
				<label for="editor-underline" class="mr-3 underline">U</label>
				<input type="checkbox" bind:checked={instance.states[state].underline} class="mr-4 mt-1 scale-125" id="editor-underline" />
				<label for="editor-size" class="mr-2">{$t("instance_editor.font.size")}</label>
				<input
					type="number"
					bind:value={instance.states[state].size}
					class="px-0.5 w-14 text-neutral-300 bg-neutral-600 border border-neutral-500 rounded-lg"
					id="editor-size"
				/>
			</div>
		</div>
	</div>
</dialog>

<style>
	dialog {
		position: fixed;
		inset: 0;
		margin: auto;
		width: min(552px, 94vw);
		max-height: 90vh;
		overflow: auto;
		background: var(--deck-bg);
		color: var(--deck-text);
		border: 1px solid var(--color-neutral-600);
		border-radius: 10px;
		font-size: 14px;
		box-shadow: 0 12px 36px #0004;
	}
	dialog::backdrop {
		background: rgb(0 0 0 / 46%);
	}
	header {
		display: flex;
		align-items: center;
		gap: 12px;
		padding: 12px 16px;
		background: var(--deck-header);
		border-bottom: 1px solid var(--deck-line);
	}
	h2 {
		flex: 1;
		font-weight: 600;
		overflow-wrap: anywhere;
	}
	header .select-wrapper {
		width: 126px;
	}
	.close {
		width: 26px;
		height: 26px;
		border-radius: 5px;
	}
	.close:hover {
		background: var(--deck-field);
	}
	.editor-body {
		display: grid;
		grid-template-columns: 146px minmax(0, 1fr);
		padding: 20px;
		gap: 24px;
	}
	.artwork,
	.fields {
		display: flex;
		flex-direction: column;
		justify-content: center;
	}
	.artwork {
		align-items: center;
		gap: 4px;
	}
	.artwork > button:not(:first-child) {
		width: 100%;
		padding: 4px;
		font-size: 13px;
	}
	.fields {
		gap: 12px;
	}
	.fields > div {
		flex-wrap: wrap;
		row-gap: 6px;
	}
	.fields label:first-child:not([for="editor-bold"]) {
		min-width: 54px;
	}
	.fields input[list],
	textarea {
		flex: 1;
		min-width: 80px;
	}
	.fields input:not([type="checkbox"]),
	textarea,
	.fields select {
		background: var(--deck-field);
		color: var(--deck-text);
		border: 1px solid var(--color-neutral-600);
		border-radius: 5px;
		height: 30px;
		padding: 3px 6px;
	}
	.fields input[type="color"] {
		width: 44px;
		padding: 2px;
	}
	.fields select {
		flex: 1;
	}
	.fields :focus-visible {
		outline: 2px solid var(--deck-accent);
	}
</style>

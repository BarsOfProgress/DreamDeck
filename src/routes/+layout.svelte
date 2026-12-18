<script lang="ts">
	import "../app.css";
	import { onMount } from "svelte";
	import { loadTheme } from "$lib/themes";

	onMount(() => {
		const subscription = loadTheme();
		return () => void subscription.then((stop) => stop());
	});
</script>

<slot />

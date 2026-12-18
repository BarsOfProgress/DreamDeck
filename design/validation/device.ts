#!/usr/bin/env -S deno run --allow-net=127.0.0.1
/// <reference lib="deno.ns" />
// Test plugin. Register controller layouts through the same protocol as physical device plugins.
const arg = (key: string) => Deno.args[Deno.args.indexOf("-" + key) + 1];
const socket = new WebSocket("ws://127.0.0.1:" + arg("port"));
const devices = [
	{ name: "Stream Deck", rows: 3, columns: 5 },
	{ name: "Deck Neo", rows: 2, columns: 4, touchpoints: 2, infobars: 1 },
	{ name: "Deck Plus", rows: 2, columns: 4, encoders: 4 },
	{ name: "Deck XL", rows: 4, columns: 8 },
	{ name: "Deck Mini", rows: 2, columns: 3 },
];
socket.onopen = () => {
	socket.send(JSON.stringify({ event: arg("registerEvent"), uuid: arg("pluginUUID") }));
	devices.forEach((device, index) => {
		const payload = { id: "qa-" + index, type: 0, encoders: 0, ...device };
		socket.send(JSON.stringify({ event: "registerDevice", payload }));
	});
};

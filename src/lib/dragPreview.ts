// WebKitGTK passes its device-pixel snapshot to GTK as a logical-size drag icon.
function preview(event: DragEvent, content: HTMLElement, scale: number) {
	if (!event.dataTransfer) return;
	const density = navigator.userAgent.includes("Linux") ? window.devicePixelRatio : 1;
	const factor = scale / density;
	const frame = document.createElement("div");
	frame.setAttribute("aria-hidden", "true");
	frame.style.cssText = "position:fixed;left:0;top:0;pointer-events:none;z-index:-1;width:max-content;overflow:hidden";
	frame.append(content);
	document.body.append(frame);

	const size = content.getBoundingClientRect();
	const width = Math.ceil(size.width * factor);
	const height = Math.ceil(size.height * factor);
	content.style.transformOrigin = "top left";
	content.style.transform = `scale(${factor})`;
	frame.style.width = width + "px";
	frame.style.height = height + "px";
	// GTK expects the pointer hotspot in the final drag icon coordinates.
	event.dataTransfer.setDragImage(frame, Math.round((width * density) / 2), Math.round((height * density) / 2));
	// The browser captures the element after the dragstart handler returns.
	requestAnimationFrame(() => frame.remove());
}

export function keyPreview(event: DragEvent) {
	const key = event.currentTarget;
	if (!(key instanceof HTMLCanvasElement)) return;
	const size = key.getBoundingClientRect();
	const style = getComputedStyle(key);
	const copy = document.createElement("canvas");
	copy.width = key.width;
	copy.height = key.height;
	copy.getContext("2d")?.drawImage(key, 0, 0);
	Object.assign(copy.style, {
		width: size.width + "px",
		height: size.height + "px",
		border: style.border,
		borderRadius: style.borderRadius,
		background: style.background,
	});
	preview(event, copy, 0.75);
}

export function actionPreview(event: DragEvent) {
	const row = event.currentTarget;
	if (!(row instanceof HTMLElement)) return;
	const label = document.createElement("div");
	label.className = "drag-action";
	for (const child of row.children) label.append(child.cloneNode(true));
	preview(event, label, 1);
}

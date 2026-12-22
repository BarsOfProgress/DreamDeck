// Category names are the keys supplied by get_categories, including groups
// shared by multiple plugins. New groups follow the user's existing order.
export function libraryOrder(names: string[], saved: string[], product: string) {
	const remaining = new Set(names);
	const known = saved.filter((name) => remaining.delete(name));
	return known.concat([...remaining].sort((a, b) => (a === product ? -1 : b === product ? 1 : a.localeCompare(b))));
}

export function moveGroup(order: string[], source: string, target: string, after: boolean) {
	if (source === target || !order.includes(source) || !order.includes(target)) return order;
	const next = order.filter((name) => name !== source);
	next.splice(next.indexOf(target) + Number(after), 0, source);
	return next;
}

use crate::store;
use std::{collections::HashMap, sync::LazyLock};
use tauri::{AppHandle, Emitter, Manager, WebviewUrl, WebviewWindowBuilder};

#[derive(serde::Deserialize)]
struct Palette {
	header: String,
	text: String,
	line: String,
	field: String,
}

static THEMES: LazyLock<HashMap<String, Palette>> = LazyLock::new(|| serde_json::from_str(include_str!("../../src/lib/themes.json")).expect("invalid theme catalogue"));

#[cfg(target_os = "linux")]
pub fn apply_header(name: &str) {
	use gtk::prelude::*;
	thread_local! {
		static CSS: gtk::CssProvider = {
			let css = gtk::CssProvider::new();
			if let Some(screen) = gtk::gdk::Screen::default() {
				gtk::StyleContext::add_provider_for_screen(&screen, &css, gtk::STYLE_PROVIDER_PRIORITY_APPLICATION);
			}
			css
		};
	}
	let p = THEMES.get(name).unwrap_or(&THEMES["Graphite"]);
	let data = format!(
		"@define-color header {}; @define-color foreground {}; @define-color divider {}; @define-color hover {};\n{}",
		p.header,
		p.text,
		p.line,
		p.field,
		include_str!("titlebar.css")
	);
	CSS.with(|css| {
		if let Err(error) = css.load_from_data(data.as_bytes()) {
			log::error!("Theme CSS: {error}");
		}
	});
}

#[tauri::command]
pub async fn open_themes(app: AppHandle) -> Result<(), String> {
	if let Some(window) = app.get_webview_window("themes") {
		window.unminimize().map_err(|e| e.to_string())?;
		return window.set_focus().map_err(|e| e.to_string());
	}
	let picker = WebviewWindowBuilder::new(&app, "themes", WebviewUrl::App("themes".into()))
		.title("DreamDeck Themes")
		.inner_size(690., 650.)
		.min_inner_size(440., 390.)
		.center()
		.visible(false)
		.build()
		.map_err(|e| e.to_string())?;
	#[cfg(target_os = "linux")]
	{
		let window = picker.clone();
		app.run_on_main_thread(move || {
			if let Ok(native) = window.gtk_window() {
				if let Err(e) = crate::titlebar::install(&native, "DreamDeck Themes") {
					log::error!("{e}");
				}
			}
			let _ = window.show();
			let _ = window.set_focus();
		})
		.map_err(|e| e.to_string())?;
	}
	#[cfg(not(target_os = "linux"))]
	picker.show().map_err(|e| e.to_string())?;
	Ok(())
}

#[tauri::command]
pub async fn select_theme(app: AppHandle, name: String) -> Result<(), String> {
	if !THEMES.contains_key(&name) {
		return Err("Unknown theme".into());
	}
	let mut settings = store::SETTINGS_MUT.lock().await;
	let previous = std::mem::replace(&mut settings.value.theme, name.clone());
	if let Err(e) = settings.save() {
		settings.value.theme = previous;
		return Err(e.to_string());
	}
	#[cfg(target_os = "linux")]
	{
		let theme = name.clone();
		app.run_on_main_thread(move || apply_header(&theme)).map_err(|e| e.to_string())?;
	}
	app.emit("theme-changed", name).map_err(|e| e.to_string())
}

#[cfg(test)]
mod tests {
	use super::*;

	#[test]
	fn catalogue_has_valid_colours_and_both_modes() {
		let entries: HashMap<String, HashMap<String, String>> = serde_json::from_str(include_str!("../../src/lib/themes.json")).unwrap();
		assert!(THEMES.contains_key("Graphite"));
		assert_eq!(entries["OLED"]["bg"], "#000000");
		for mode in ["light", "dark"] {
			assert!(entries.values().filter(|p| p["mode"] == mode).count() >= 25);
		}
		for palette in entries.values() {
			for key in ["bg", "panel", "header", "field", "text", "muted", "line", "accent"] {
				let value = &palette[key];
				assert!(value.starts_with('#') && value.len() == 7 && value[1..].bytes().all(|b| b.is_ascii_hexdigit()));
			}
		}
	}
}

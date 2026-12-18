use crate::{shared::PRODUCT_NAME, store::Settings};

#[cfg(target_os = "linux")]
pub fn sync(app: &tauri::AppHandle, settings: &Settings) -> anyhow::Result<()> {
	use tauri::Manager;
	let directory = app.path().config_dir()?.join("autostart");
	let executable = app.env().appimage.map(std::path::PathBuf::from).unwrap_or(std::env::current_exe()?);
	update_shortcut(&directory, &executable, settings)
}

#[cfg(target_os = "linux")]
fn update_shortcut(directory: &std::path::Path, executable: &std::path::Path, settings: &Settings) -> anyhow::Result<()> {
	use gtk::glib::{KeyFile, KeyFileFlags};
	use std::fs;

	let file = directory.join("dreamdeck.desktop");
	if !settings.autolaunch {
		if let Err(error) = fs::remove_file(file) {
			if error.kind() != std::io::ErrorKind::NotFound {
				return Err(error.into());
			}
		}
		return Ok(());
	}

	fs::create_dir_all(directory)?;
	let entry = KeyFile::new();
	let group = "Desktop Entry";
	if file.try_exists()? {
		entry.load_from_file(&file, KeyFileFlags::KEEP_COMMENTS | KeyFileFlags::KEEP_TRANSLATIONS)?;
	}
	let path = executable.to_str().ok_or_else(|| anyhow::anyhow!("Invalid executable path"))?;
	// Desktop Entry Exec quoting is separate from the key-file escaping GLib applies.
	let mut command = path.replace('%', "%%");
	if path.contains(|c: char| c.is_whitespace() || "\"'\\><~|&;$*?#()`".contains(c)) {
		command = format!("\"{}\"", command.replace('\\', "\\\\").replace('"', "\\\"").replace('$', "\\$").replace('`', "\\`"));
	}
	if settings.start_minimized {
		command.push_str(" --hide");
	}
	entry.set_string(group, "Type", "Application");
	entry.set_string(group, "Name", PRODUCT_NAME);
	entry.set_string(group, "Comment", "Start DreamDeck at login");
	entry.set_string(group, "Exec", &command);
	entry.set_boolean(group, "Terminal", false);
	entry.set_boolean(group, "StartupNotify", false);
	if fs::read_to_string(&file).ok().as_deref() != Some(entry.to_data().as_str()) {
		entry.save_to_file(file)?;
	}
	Ok(())
}

#[cfg(not(target_os = "linux"))]
pub fn sync(_app: &tauri::AppHandle, settings: &Settings) -> anyhow::Result<()> {
	let executable = std::env::current_exe()?;
	let mut builder = auto_launch::AutoLaunchBuilder::new();
	builder.set_app_name(PRODUCT_NAME).set_app_path(&executable.to_string_lossy()).set_use_launch_agent(true);
	if settings.start_minimized {
		builder.set_args(&["--hide"]);
	}
	let launcher = builder.build()?;
	if settings.autolaunch {
		launcher.enable()?;
	} else {
		launcher.disable()?;
	}
	Ok(())
}

#[cfg(all(test, target_os = "linux"))]
mod tests {
	use super::*;

	#[test]
	fn login_shortcut_tracks_settings() -> anyhow::Result<()> {
		let directory = std::env::temp_dir().join(format!("dreamdeck-test-{}", std::process::id()));
		std::fs::create_dir(&directory)?;
		let desktop = directory.join("dreamdeck.desktop");
		let executable = std::path::Path::new("/opt/Dream Deck/dreamdeck");
		let mut settings: Settings = serde_json::from_str(r#"{"autolaunch":true}"#)?;
		assert!(settings.start_minimized);
		for minimized in [true, false, true] {
			settings.start_minimized = minimized;
			update_shortcut(&directory, executable, &settings)?;
			let data = std::fs::read_to_string(&desktop)?;
			let command = data.lines().find_map(|line| line.strip_prefix("Exec=")).unwrap();
			let flag = if minimized { " --hide" } else { "" };
			assert_eq!(command, format!("\"/opt/Dream Deck/dreamdeck\"{flag}"));
		}
		settings.autolaunch = false;
		update_shortcut(&directory, executable, &settings)?;
		assert!(!desktop.exists());
		std::fs::remove_dir(directory)?;
		Ok(())
	}
}

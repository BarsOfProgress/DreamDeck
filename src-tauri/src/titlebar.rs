use gtk::prelude::*;

/// A client-side GTK titlebar keeps compositor move, resize and window menu gestures.
pub fn install(window: &gtk::ApplicationWindow) -> Result<(), gtk::glib::Error> {
	let bar = gtk::HeaderBar::new();
	bar.set_widget_name("dreamdeck-header");
	bar.set_has_subtitle(false);
	bar.set_spacing(2);
	for control in [Control::Close, Control::Maximize, Control::Minimize] {
		bar.pack_end(&control.button(window));
	}

	let title = gtk::Box::new(gtk::Orientation::Horizontal, 7);
	let mark = gtk::DrawingArea::new();
	mark.set_size_request(18, 18);
	mark.set_valign(gtk::Align::Center);
	let loader = gtk::gdk_pixbuf::PixbufLoader::new();
	loader.set_size(36, 36);
	loader.write(include_bytes!("../icons/dreamdeck.svg"))?;
	loader.close()?;
	if let Some(logo) = loader.pixbuf() {
		mark.connect_draw(move |_, cr| {
			use gtk::gdk::prelude::GdkContextExt;
			cr.scale(0.5, 0.5);
			cr.set_source_pixbuf(&logo, 0.0, 0.0);
			let _ = cr.paint();
			gtk::glib::Propagation::Proceed
		});
	}
	title.pack_start(&mark, false, false, 0);
	title.pack_start(&gtk::Label::new(Some(crate::shared::PRODUCT_NAME)), false, false, 0);
	bar.set_custom_title(Some(&title));

	let css = gtk::CssProvider::new();
	css.load_from_data(include_bytes!("titlebar.css"))?;
	gtk::StyleContext::add_provider_for_screen(
		&gtk::prelude::WidgetExt::screen(window).expect("GTK window has a screen"),
		&css,
		gtk::STYLE_PROVIDER_PRIORITY_APPLICATION,
	);
	window.set_titlebar(Some(&bar));
	bar.show_all();
	Ok(())
}

#[derive(Clone, Copy)]
enum Control {
	Minimize,
	Maximize,
	Close,
}

impl Control {
	fn button(self, window: &gtk::ApplicationWindow) -> gtk::Button {
		let button = gtk::Button::new();
		button.style_context().add_class("deck-control");
		button.set_valign(gtk::Align::Center);
		if matches!(self, Self::Close) {
			button.style_context().add_class("deck-close");
		}

		let update_label = move |button: &gtk::Button, maximized: bool| {
			let label = match self {
				Self::Minimize => "Minimize",
				Self::Maximize if maximized => "Restore",
				Self::Maximize => "Maximize",
				Self::Close => "Close",
			};
			button.set_tooltip_text(Some(label));
			if let Some(accessible) = button.accessible() {
				accessible.set_name(label);
			}
			button.queue_draw();
		};
		update_label(&button, window.is_maximized());
		if matches!(self, Self::Maximize) {
			let weak = button.downgrade();
			window.connect_is_maximized_notify(move |window| {
				if let Some(button) = weak.upgrade() {
					update_label(&button, window.is_maximized());
				}
			});
		}

		let weak = window.downgrade();
		button.connect_clicked(move |_| {
			if let Some(window) = weak.upgrade() {
				match self {
					Self::Minimize => window.iconify(),
					Self::Maximize if window.is_maximized() => window.unmaximize(),
					Self::Maximize => window.maximize(),
					Self::Close => window.close(),
				}
			}
		});

		let icon = gtk::DrawingArea::new();
		icon.set_size_request(16, 16);
		let weak = window.downgrade();
		icon.connect_draw(move |area, cr| {
			let color = area.style_context().color(area.state_flags());
			cr.set_source_rgb(color.red(), color.green(), color.blue());
			cr.translate((area.allocated_width() / 2) as f64, (area.allocated_height() / 2) as f64);
			cr.set_line_width(1.2);
			match self {
				Self::Minimize => {
					cr.move_to(-5.0, 0.5);
					cr.line_to(5.0, 0.5);
				}
				Self::Maximize if weak.upgrade().is_some_and(|w| w.is_maximized()) => {
					cr.rectangle(-5.0, -2.5, 7.5, 7.5);
					cr.move_to(-2.5, -3.0);
					cr.line_to(-2.5, -5.0);
					cr.line_to(5.0, -5.0);
					cr.line_to(5.0, 2.5);
					cr.line_to(3.0, 2.5);
				}
				Self::Maximize => cr.rectangle(-4.5, -4.5, 9.0, 9.0),
				Self::Close => {
					cr.move_to(-4.5, -4.5);
					cr.line_to(4.5, 4.5);
					cr.move_to(4.5, -4.5);
					cr.line_to(-4.5, 4.5);
				}
			}
			let _ = cr.stroke();
			gtk::glib::Propagation::Proceed
		});
		button.add(&icon);
		button
	}
}

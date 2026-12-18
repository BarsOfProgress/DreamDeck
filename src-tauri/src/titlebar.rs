use gtk::prelude::*;

/// A client-side GTK titlebar keeps compositor move, resize and window menu gestures.
pub fn install(window: &gtk::ApplicationWindow) -> Result<(), gtk::glib::Error> {
	let bar = gtk::HeaderBar::new();
	bar.set_widget_name("dreamdeck-header");
	bar.set_has_subtitle(false);
	bar.set_show_close_button(true);
	bar.set_decoration_layout(Some(":minimize,maximize,close"));

	let title = gtk::Box::new(gtk::Orientation::Horizontal, 7);
	let mark = gtk::Grid::new();
	mark.set_column_spacing(2);
	mark.set_row_spacing(2);
	mark.set_valign(gtk::Align::Center);
	for i in 0..4 {
		let tile = gtk::Frame::new(None);
		tile.set_shadow_type(gtk::ShadowType::None);
		tile.set_size_request(6, 6);
		tile.style_context().add_class("deck-tile");
		mark.attach(&tile, i % 2, i / 2, 1, 1);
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

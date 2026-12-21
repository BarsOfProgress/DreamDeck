"""Native credential entry, run separately from the plugin event loop."""
import socket
import threading
import gi
gi.require_version('Gtk', '3.0')
from gi.repository import Gtk, GLib
import deck
import phoenix_auth


def finish(message):
    if not message:
        Gtk.main_quit()
        return
    status.set_text(message)
    submit.set_sensitive(True)
    fields.set_sensitive(True)


def connect(client_id, secret):
    try:
        with socket.socket(socket.AF_UNIX) as sock:
            phoenix_auth.authorise(deck.RPC(sock), client_id, secret)
    except phoenix_auth.AuthError as exc:
        message = str(exc)
    except deck.Rejected:
        message = 'Phoenix declined the request. Check the client ID and approve access.'
    except OSError:
        message = 'Check that Discord Phoenix is running and try again.'
    except Exception:
        message = 'Authorisation failed. Check your Discord application and try again.'
    else:
        message = None
    GLib.idle_add(finish, message)


def submit_form(*_):
    app_id = client.get_text().strip()
    password = secret.get_text().strip()
    if not app_id.isascii() or not app_id.isdecimal() or not password:
        status.set_text('Enter the numeric application ID and client secret.')
        return
    submit.set_sensitive(False)
    fields.set_sensitive(False)
    status.set_text('Approve the request in Discord Phoenix…')
    threading.Thread(target=connect, args=(app_id, password), daemon=True).start()


window = Gtk.Window(title='DreamDeck · Discord Phoenix')
window.connect('destroy', Gtk.main_quit)
window.set_border_width(22)
box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
window.add(box)
fields = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
box.add(fields)
client = Gtk.Entry(placeholder_text='Application ID (Client ID)')
secret = Gtk.Entry(placeholder_text='Client secret', visibility=False)
secret.set_input_purpose(Gtk.InputPurpose.PASSWORD)
for label, entry in [('Discord application ID', client), ('Client secret', secret)]:
    fields.add(Gtk.Label(label=label, xalign=0))
    fields.add(entry)
fields.add(Gtk.LinkButton.new_with_label('https://discord.com/developers/applications',
                                         'Open Discord Developer Portal'))
status = Gtk.Label(label='DreamDeck stores your credentials in the desktop keyring.',
                   wrap=True, xalign=0, width_chars=44, max_width_chars=44)
box.add(status)
submit = Gtk.Button(label='Authorise in Phoenix')
submit.connect('clicked', submit_form)
secret.connect('activate', submit_form)
box.add(submit)
window.show_all()
Gtk.main()

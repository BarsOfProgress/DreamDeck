"""Use native GTK for credentials. The HTML inspector only requests this window."""

import json
import subprocess
import threading

import flux
import requests

ATTRS = ["application", "io.mef.fluxer.sdPlugin", "service", "fluxer"]


def keyring(command, account=None):
    args = ["/usr/bin/secret-tool", command]
    if command == "store":
        args.append("--label=Gridlock · Fluxer")
    result = subprocess.run(
        args + ATTRS,
        capture_output=True,
        check=False,
        timeout=60,
        input=json.dumps(account).encode() if account else None,
    )
    if result.returncode:
        if command == "lookup" and not result.stderr:
            return None
        raise RuntimeError("Keyring unavailable")
    if command == "lookup":
        return json.loads(result.stdout)


def main():
    import gi

    gi.require_version("Gtk", "3.0")
    from gi.repository import GLib, Gtk

    win = Gtk.Window(title="Gridlock · Fluxer")
    win.set_border_width(20)
    win.connect("destroy", Gtk.main_quit)
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
    win.add(box)

    def field(name, private=False):
        entry = Gtk.Entry(placeholder_text=name, visibility=not private)
        if private:
            entry.set_input_purpose(Gtk.InputPurpose.PASSWORD)
        box.add(entry)
        return entry

    server = field("Trusted HTTPS instance")
    server.set_text(flux.DEFAULT)
    method = Gtk.ComboBoxText()
    for option in ("Email and password", "Personal access token"):
        method.append_text(option)
    method.set_active(0)
    box.add(method)
    email = field("Email")
    secret = field("Password", True)
    code = field("Authenticator code", True)
    info = Gtk.Label(
        label="Use your own Fluxer account. Only the session token and server addresses are saved in your keyring.",
        wrap=True,
        xalign=0,
        width_chars=46,
        max_width_chars=46,
    )
    box.add(info)
    submit = Gtk.Button(label="Sign in")
    box.add(submit)
    ticket = None

    def mode(*_):
        token = method.get_active() == 1
        email.set_visible(not token)
        secret.set_text("")
        secret.set_placeholder_text("Fluxer user token" if token else "Password")

    def finish(message=None, next_ticket=None):
        nonlocal ticket
        if not message:
            Gtk.main_quit()
            return
        ticket = next_ticket
        info.set_text(message)
        code.set_visible(bool(ticket))
        for w in (method, server, email, secret):
            w.set_sensitive(not ticket)
        submit.set_sensitive(True)

    def run(host, username, password, token_mode, otp):
        try:
            endpoints = flux.discover(host)
            if token_mode:
                token = password.strip()
            else:
                path, body = (
                    ("/v1/auth/login/mfa/totp", {"ticket": ticket, "code": otp})
                    if ticket
                    else ("/v1/auth/login", {"email": username, "password": password})
                )
                response = flux.request(
                    endpoints["api"], path, method="POST", data=body
                )
                if response.get("ticket"):
                    GLib.idle_add(
                        finish, "Enter your authenticator code.", response["ticket"]
                    )
                    return
                token = response["token"]
            if not token:
                raise ValueError()
            user = flux.request(endpoints["api"], "/v1/users/@me", token)
            if not user.get("id"):
                raise ValueError()
            keyring("store", dict(**endpoints, token=token))
        except requests.HTTPError as e:
            status = e.response.status_code
            message = f"Sign-in declined (HTTP {status}). Check your details. If Fluxer requires browser verification, use the token option."
        except (RuntimeError, FileNotFoundError, subprocess.TimeoutExpired):
            message = (
                "Unlock the desktop keyring and check that secret-tool is installed."
            )
        except Exception:
            message = "Check the instance, connection and account details."
        else:
            message = None
        GLib.idle_add(finish, message)

    def submit_form(*_):
        args = (
            server.get_text().strip(),
            email.get_text().strip(),
            secret.get_text(),
            method.get_active() == 1,
            code.get_text().strip(),
        )
        if not args[2]:
            return
        for w in (method, server, email, secret, submit):
            w.set_sensitive(False)
        info.set_text("Connecting to Fluxer…")
        threading.Thread(target=run, args=args, daemon=True).start()

    method.connect("changed", mode)
    submit.connect("clicked", submit_form)
    win.show_all()
    code.hide()
    Gtk.main()


if __name__ == "__main__":
    main()

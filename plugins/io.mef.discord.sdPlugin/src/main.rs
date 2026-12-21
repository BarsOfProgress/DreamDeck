mod actions;
mod alerts;
mod rpc;
use anyhow::{Context, Result, ensure};
use rpc::Rpc;
use serde_json::{Value as V, json};
use std::{
    collections::HashMap,
    env,
    io::ErrorKind,
    net::TcpStream,
    time::{Duration, Instant},
};
use tungstenite::{Error, Message, WebSocket};
type Deck = WebSocket<TcpStream>;

fn send(ws: &mut Deck, ctx: &str, event: &str, payload: V) -> Result<()> {
    ws.send(Message::Text(
        json!({"event":event,"context":ctx,"payload":payload})
            .to_string()
            .into(),
    ))?;
    Ok(())
}
#[derive(Default)]
struct Key {
    kind: String,
    s: V,
    last: V,
    down: Option<Instant>,
}
#[derive(Clone, Copy, PartialEq)]
enum Release {
    Mute,
    Unmute,
    StopTalking,
}
impl Release {
    fn apply(self, r: &mut Rpc) -> Result<()> {
        match self {
            Self::StopTalking => r.call("PUSH_TO_TALK", json!({"active":false}))?,
            Self::Mute | Self::Unmute => {
                r.call("SET_VOICE_SETTINGS", json!({"mute":self==Self::Mute}))?
            }
        };
        Ok(())
    }
}
#[derive(Default)]
struct Session {
    keys: HashMap<String, Key>,
    widgets: HashMap<String, alerts::Widget>,
    rpc: Option<Rpc>,
    held: Option<(String, Release)>,
    pending_release: Option<Release>,
}
impl Session {
    fn online(&mut self) -> Result<&mut Rpc> {
        if self.rpc.is_none() {
            self.rpc = Some(Rpc::login()?);
            eprintln!("Discord authenticated")
        }
        let r = self.rpc.as_mut().unwrap();
        if let Some(release) = self.pending_release {
            release.apply(r)?;
            self.pending_release = None;
        }
        Ok(r)
    }
    fn release(&mut self, explicit: bool) -> Result<()> {
        if let Some((_, release)) = self.held.take() {
            // Never unmute on disappearance, broken transport or a later reconnect.
            if release == Release::Unmute {
                if explicit && let Some(r) = self.rpc.as_mut() {
                    release.apply(r)?;
                }
                return Ok(());
            }
            self.pending_release = Some(release);
            self.online()?;
        }
        Ok(())
    }
    fn event(&mut self, v: &V, ctx: &str) -> Result<bool> {
        let evt = v["event"].as_str().unwrap_or("");
        if matches!(evt, "keyUp" | "willDisappear") {
            if evt == "keyUp"
                && let Some(key) = self.keys.get_mut(ctx)
                && let Some(start) = key.down.take()
            {
                let s = key.s.clone();
                let scope = alerts::scope(&key.kind, &s)?;
                alerts::trigger(self.online()?, scope, &s, start.elapsed())?;
                return Ok(true);
            }
            if evt == "willDisappear" {
                self.keys.remove(ctx);
            }
            if self.held.as_ref().is_some_and(|h| h.0 == ctx) {
                self.release(evt == "keyUp")?;
                return Ok(true);
            }
            return Ok(false);
        }
        if !matches!(
            evt,
            "willAppear" | "didReceiveSettings" | "keyDown" | "dialDown" | "dialRotate"
        ) {
            return Ok(false);
        }
        let kind = v["action"]
            .as_str()
            .unwrap_or("")
            .rsplit('.')
            .next()
            .unwrap();
        let entry = self.keys.entry(ctx.into()).or_default();
        if !kind.is_empty() {
            entry.kind = kind.into()
        }
        if let Some(s) = v["payload"].get("settings") {
            entry.s = s.clone()
        }
        if matches!(evt, "willAppear" | "didReceiveSettings") {
            entry.last = V::Null;
            return Ok(true);
        }
        if matches!(entry.kind.as_str(), "alerts" | "stats") && evt == "keyDown" {
            entry.down = Some(Instant::now());
            return Ok(false);
        }
        let kind = entry.kind.clone();
        let s = entry.s.clone();
        if evt.starts_with("dial") && !matches!(kind.as_str(), "user" | "volume") {
            return Ok(false);
        }
        if actions::local(&kind, &s)? {
            return Ok(true);
        }
        if matches!(kind.as_str(), "talk" | "quiet" | "mute" | "deaf") {
            ensure!(self.held.is_none(), "Release the active hold first");
            if matches!(kind.as_str(), "talk" | "quiet") {
                let r = self.online()?;
                let release = if kind == "quiet" {
                    Release::Unmute
                } else {
                    let voice = r.call("GET_VOICE_SETTINGS", json!({}))?;
                    match voice["mode"]["type"].as_str() {
                        Some("PUSH_TO_TALK") => Release::StopTalking,
                        Some("VOICE_ACTIVITY") => Release::Mute,
                        _ => anyhow::bail!("Cannot determine input mode"),
                    }
                };
                let pressed = if release == Release::StopTalking {
                    r.call("PUSH_TO_TALK", json!({"active":true})).map(|_| ())
                } else {
                    actions::press(r, &kind, &s, None, false)
                };
                if let Err(e) = pressed {
                    if release != Release::Unmute {
                        self.pending_release = Some(release)
                    }
                    return Err(e);
                }
                self.held = Some((ctx.into(), release));
                return Ok(true);
            }
        }
        let ticks = if evt == "dialRotate" {
            Some(v["payload"]["ticks"].as_i64().context("Missing ticks")?)
        } else {
            None
        };
        actions::press(self.online()?, &kind, &s, ticks, evt == "dialDown")?;
        Ok(true)
    }
    fn refresh(&mut self, ws: &mut Deck, slow: bool) -> Result<()> {
        for (ctx, key) in &mut self.keys {
            if key.kind == "notifications"
                && let Ok(enabled) = actions::popups(false)
            {
                key.paint(ws, ctx, json!(!enabled))?
            }
        }
        if self.pending_release.is_none()
            && !self
                .keys
                .values()
                .any(|k| !matches!(k.kind.as_str(), "notifications" | "server"))
        {
            return Ok(());
        }
        let r = self.online()?;
        r.voice = r.call("GET_VOICE_SETTINGS", json!({}))?;
        let r = self.rpc.as_mut().unwrap();
        let mut selected = None;
        let mut channels = HashMap::new();
        self.widgets.retain(|id, _| {
            self.keys
                .values()
                .any(|k| k.kind == "stats" && k.s["online"] == true && k.s["server"] == *id)
        });
        for (ctx, key) in &mut self.keys {
            let s = &key.s;
            let side = if s["side"] == "input" {
                "input"
            } else {
                "output"
            };
            let value = match key.kind.as_str() {
                "alerts" | "stats" => match alerts::scope(&key.kind, s) {
                    Ok(scope) => {
                        let mut value = r.alerts.display(scope);
                        if key.kind == "stats" && s["online"] == true {
                            let count = self.widgets.entry(scope.into()).or_default().poll(scope);
                            value[1] = json!(format!(
                                "{} online\n{} alerts",
                                count,
                                value[1].as_str().unwrap_or("?")
                            ));
                        }
                        value
                    }
                    Err(_) => json!([false, "Server?"]),
                },
                "mute" | "quiet" => r.voice["mute"].clone(),
                "talk" if r.voice["mode"]["type"] == "PUSH_TO_TALK" => json!(
                    self.held
                        .as_ref()
                        .is_some_and(|(id, release)| id == ctx && *release == Release::StopTalking)
                ),
                "talk" => r.voice["mute"]
                    .as_bool()
                    .map(|m| json!(!m))
                    .unwrap_or_default(),
                "deaf" => r.voice["deaf"].clone(),
                "mode" => json!(r.voice["mode"]["type"] == "PUSH_TO_TALK"),
                "video" | "share" => r.media[&key.kind].clone(),
                "device" => {
                    json!(
                        s["device"].is_string()
                            && s["device"] == r.voice[side]["device_id"]
                            && (s["side"] != "both" || s["mic"] == r.voice["input"]["device_id"])
                    )
                }
                "volume" => level(&r.voice[side]),
                "user" | "voice" if slow && self.held.is_none() => {
                    let current = selected.get_or_insert_with(|| {
                        r.call("GET_SELECTED_VOICE_CHANNEL", json!({}))
                            .unwrap_or_default()
                    });
                    if key.kind == "user" {
                        actions::member(current, s)
                            .map(level)
                            .unwrap_or(json!("Away"))
                    } else if let Ok(id) = actions::id(s, "channel") {
                        let ch = channels.entry(id.to_owned()).or_insert_with(|| {
                            r.call("GET_CHANNEL", json!({"channel_id":id}))
                                .unwrap_or_default()
                        });
                        let name = ch["name"]
                            .as_str()
                            .unwrap_or("Voice")
                            .chars()
                            .take(10)
                            .collect::<String>();
                        let count = ch["voice_states"]
                            .as_array()
                            .map(|v| v.len().to_string())
                            .unwrap_or("?".into());
                        json!([current["id"] == id, format!("{name}\n{count}")])
                    } else {
                        json!(current["id"].is_string())
                    }
                }
                _ => continue,
            };
            key.paint(ws, ctx, value)?;
        }
        Ok(())
    }
}
fn level(v: &V) -> V {
    if v["mute"] == true {
        return json!("Muted");
    }
    v["volume"]
        .as_f64()
        .map(|n| json!(format!("{n:.0}%")))
        .unwrap_or_default()
}
impl Key {
    fn paint(&mut self, ws: &mut Deck, ctx: &str, value: V) -> Result<()> {
        if value == self.last {
            return Ok(());
        }
        if let Some(b) = value.as_bool().or(value[0].as_bool()) {
            send(ws, ctx, "setState", json!({"state":u8::from(b)}))?
        }
        if let Some(t) = value.as_str().or(value[1].as_str()) {
            if ctx.contains(".Encoder.") {
                send(ws, ctx, "setFeedback", json!({"title":t}))?
            } else {
                send(ws, ctx, "setTitle", json!({"title":t,"target":0}))?
            }
        }
        self.last = value;
        Ok(())
    }
}
fn run(ws: &mut Deck, state: &mut Session) -> Result<()> {
    let mut dialog: Option<std::process::Child> = None;
    let mut next = Instant::now();
    let mut slow = next;
    loop {
        if let Some(child) = dialog.as_mut()
            && let Some(status) = child.try_wait()?
        {
            dialog = None;
            if status.success() && state.held.is_none() {
                state.rpc = None;
                next = Instant::now();
            }
        }
        match ws.read() {
            Ok(Message::Text(t)) => {
                let v: V = serde_json::from_str(&t)?;
                if let Some(ctx) = v["context"].as_str() {
                    if v["event"] == "sendToPlugin" {
                        let p = &v["payload"];
                        let reply = if p["authorize"] == true
                            && dialog.is_none()
                            && state.held.is_none()
                        {
                            let mut command = std::process::Command::new(env::current_exe()?);
                            command.arg("--authorize");
                            if p["alerts"] == true {
                                command.arg("--alerts");
                            }
                            if p["media"] == true {
                                command.arg("--media");
                            }
                            dialog = Some(command.spawn()?);
                            json!({"status":"Complete the KDE dialog"})
                        } else if p["list"].is_string() {
                            state
                                .online()
                                .and_then(|r| actions::choices(r, p))
                                .unwrap_or_else(|e| json!({"status":e.to_string()}))
                        } else {
                            json!({"status":if dialog.is_some(){"Authorizing…"}else if state.rpc.is_some(){"Connected"}else{"Disconnected"}})
                        };
                        send(ws, ctx, "sendToPropertyInspector", reply)?;
                        continue;
                    }
                    match state.event(&v, ctx) {
                        Ok(true) => {
                            next = Instant::now();
                            if v["event"] == "keyDown"
                                || v["event"] == "dialDown"
                                || v["event"] == "dialRotate"
                                || v["event"] == "didReceiveSettings"
                            {
                                slow = next
                            }
                        }
                        Ok(false) => {}
                        Err(e) => {
                            eprintln!("Action: {e}");
                            if state.pending_release.is_some() {
                                state.rpc = None;
                                next = Instant::now();
                            }
                            send(ws, ctx, "showAlert", json!({}))?;
                        }
                    }
                }
            }
            Ok(Message::Close(_)) => return Ok(()),
            Err(Error::Io(e))
                if matches!(e.kind(), ErrorKind::WouldBlock | ErrorKind::TimedOut) => {}
            Err(e) => return Err(e.into()),
            _ => {}
        }
        if Instant::now() >= next {
            let detailed = Instant::now() >= slow;
            if detailed {
                slow = Instant::now() + Duration::from_secs(8)
            }
            let delay = match state.refresh(ws, detailed) {
                Ok(()) => 2,
                Err(e) => {
                    eprintln!("Discord: {e}");
                    state.rpc = None;
                    5
                }
            };
            next = Instant::now() + Duration::from_secs(delay);
        }
    }
}
fn main() -> Result<()> {
    let args: Vec<_> = env::args().collect();
    if args.get(1).is_some_and(|a| a == "--check") {
        let mut rpc = Rpc::login()?;
        let settings = rpc.call("GET_VOICE_SETTINGS", json!({}))?;
        ensure!(settings["mute"].is_boolean(), "No voice settings returned");
        eprintln!("Authenticated. Voice settings available.");
        return Ok(());
    }
    if args.get(1).is_some_and(|a| a == "--authorize") {
        return rpc::authorize();
    }
    let arg = |name: &str| {
        args.windows(2)
            .find(|a| a[0] == name)
            .map(|a| &a[1])
            .context("Launch via Gridlock or use --authorize")
    };
    let port = arg("-port")?.parse::<u16>()?;
    let stream = TcpStream::connect(("127.0.0.1", port))?;
    let (mut ws, _) = tungstenite::client(format!("ws://127.0.0.1:{port}"), stream)?;
    ws.get_mut()
        .set_read_timeout(Some(Duration::from_millis(150)))?;
    ws.send(Message::Text(
        json!({"event":arg("-registerEvent")?,"uuid":arg("-pluginUUID")?})
            .to_string()
            .into(),
    ))?;
    let mut session = Session::default();
    let result = run(&mut ws, &mut session);
    session.release(false)?;
    result
}

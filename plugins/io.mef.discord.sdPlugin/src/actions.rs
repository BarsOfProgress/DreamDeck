use crate::rpc::Rpc;
use anyhow::{Context, Result, bail, ensure};
use serde_json::{Value as V, json};
use std::process::Command;

pub fn id<'a>(s: &'a V, key: &str) -> Result<&'a str> {
    let value = s[key].as_str().unwrap_or("");
    ensure!(
        !value.is_empty() && value.bytes().all(|b| b.is_ascii_digit()) && value.parse::<u64>()? > 0,
        "Set a valid {key} ID"
    );
    Ok(value)
}
fn target(s: &V, old: &V, ticks: Option<i64>, max: f64) -> Result<f64> {
    let step = s["amount"].as_f64().unwrap_or(5.);
    let base = old.as_f64().context("Volume unavailable")?;
    let v = match (ticks, s["operation"].as_str()) {
        (Some(t), _) => base + t as f64 * step,
        (_, Some("set")) => step,
        (_, Some("lower")) => base - step,
        _ => base + step,
    };
    Ok(v.clamp(0., max))
}
pub fn popups(change: bool) -> Result<bool> {
    let args = [
        "--file",
        "plasmanotifyrc",
        "--group",
        "Applications",
        "--group",
        "discord",
        "--key",
        "ShowPopups",
    ];
    let o = Command::new("kreadconfig6")
        .args(args)
        .args(["--default", "true"])
        .output()?;
    ensure!(o.status.success(), "Cannot read Plasma settings");
    let on = String::from_utf8(o.stdout)?.trim() == "true";
    if change {
        ensure!(
            Command::new("kwriteconfig6")
                .args(args)
                .args([
                    "--notify",
                    "--type",
                    "bool",
                    if on { "false" } else { "true" }
                ])
                .status()?
                .success(),
            "Cannot update Plasma settings"
        );
    }
    Ok(on ^ change)
}
pub fn member<'a>(channel: &'a V, s: &V) -> Result<&'a V> {
    let uid = id(s, "user")?;
    channel["voice_states"]
        .as_array()
        .and_then(|a| a.iter().find(|m| m["user"]["id"] == uid))
        .context("User absent from voice channel")
}
pub fn local(action: &str, s: &V) -> Result<bool> {
    match action {
        "server" => {
            let url = format!("discord://-/channels/{}", id(s, "server")?);
            ensure!(
                Command::new("xdg-open").arg(url).status()?.success(),
                "Discord URI handler failed"
            );
        }
        "notifications" => {
            popups(true)?;
        }
        _ => return Ok(false),
    }
    Ok(true)
}
pub fn press(r: &mut Rpc, action: &str, s: &V, ticks: Option<i64>, dial: bool) -> Result<()> {
    let mut args = json!({});
    let cmd = match action {
        "video" => "TOGGLE_VIDEO",
        "share" => "TOGGLE_SCREENSHARE",
        "sound" => {
            args["sound_id"] = json!(id(s, "sound")?);
            if !s["server"].as_str().unwrap_or("").is_empty() {
                args["guild_id"] = json!(id(s, "server")?)
            }
            "PLAY_SOUNDBOARD_SOUND"
        }
        "text" => {
            args["channel_id"] = json!(id(s, "channel")?);
            "SELECT_TEXT_CHANNEL"
        }
        "voice" => {
            let mode = s["operation"].as_str().unwrap_or("toggle");
            let current = r.call("GET_SELECTED_VOICE_CHANNEL", json!({}))?;
            let dest = if mode == "leave" {
                V::Null
            } else {
                json!(id(s, "channel")?)
            };
            if current["id"] == dest && mode == "join" {
                return Ok(());
            }
            args["channel_id"] = if mode == "toggle" && current["id"] == dest {
                V::Null
            } else {
                dest
            };
            if !args["channel_id"].is_null() && current["id"].is_string() && s["move"] == true {
                args["force"] = json!(true)
            }
            "SELECT_VOICE_CHANNEL"
        }
        "user" => {
            let channel = r.call("GET_SELECTED_VOICE_CHANNEL", json!({}))?;
            let m = member(&channel, s)?;
            args["user_id"] = m["user"]["id"].clone();
            if !dial
                && ticks.is_none()
                && (s["operation"] == "silence" || s["operation"] == "unmute")
            {
                args["mute"] = json!(s["operation"] == "silence");
            } else if dial || (ticks.is_none() && s["operation"] == "mute") {
                args["mute"] = json!(!m["mute"].as_bool().context("Mute unavailable")?);
            } else {
                args["volume"] = json!(target(s, &m["volume"], ticks, 200.)?.round() as i64)
            }
            "SET_USER_VOICE_SETTINGS"
        }
        "device" | "volume" | "mute" | "deaf" | "mode" | "talk" | "quiet" => {
            let side = if s["side"] == "input" {
                "input"
            } else {
                "output"
            };
            let key = if dial {
                if side == "input" { "mute" } else { "deaf" }
            } else {
                action
            };
            if key == "device" {
                let dev = s["device"]
                    .as_str()
                    .filter(|v| !v.is_empty())
                    .context("Set device ID")?;
                args[side] = json!({"device_id":dev});
                if s["side"] == "both" {
                    args["input"] = json!({"device_id":s["mic"].as_str().filter(|v|!v.is_empty()).context("Set input device")?})
                }
            } else if matches!(key, "talk" | "quiet") {
                args["mute"] = json!(key == "quiet")
            } else {
                let voice = r.call("GET_VOICE_SETTINGS", json!({}))?;
                match key {
                    "mode" => {
                        let mode = voice["mode"]["type"]
                            .as_str()
                            .context("Input mode unavailable")?;
                        args["mode"] = json!({"type":if mode=="VOICE_ACTIVITY"{"PUSH_TO_TALK"}else{"VOICE_ACTIVITY"}})
                    }
                    "volume" => {
                        args[side] = json!({"volume":target(s,&voice[side]["volume"],ticks,if side=="input"{100.}else{200.})?})
                    }
                    _ => {
                        args[key] = json!(match s["operation"].as_str() {
                            Some("on") => true,
                            Some("off") => false,
                            _ => !voice[key].as_bool().context("Voice flag unavailable")?,
                        })
                    }
                }
            }
            "SET_VOICE_SETTINGS"
        }
        _ => bail!("Unknown action"),
    };
    r.call(cmd, args)?;
    Ok(())
}
pub fn choices(r: &mut Rpc, s: &V) -> Result<V> {
    let mut choices = Vec::new();
    match s["list"].as_str() {
        Some("server") => {
            for g in r.call("GET_GUILDS", json!({}))?["guilds"]
                .as_array()
                .context("No servers")?
            {
                choices.push(json!([g["id"], g["name"]]))
            }
        }
        Some("channel") => {
            for c in r.call("GET_CHANNELS", json!({"guild_id":id(s,"server")?}))?["channels"]
                .as_array()
                .context("No channels")?
            {
                if matches!(c["type"].as_u64(), Some(2 | 13)) == (s["voice"] == true) {
                    choices.push(json!([c["id"], c["name"]]))
                }
            }
        }
        Some("user") => {
            for m in r.call("GET_SELECTED_VOICE_CHANNEL", json!({}))?["voice_states"]
                .as_array()
                .context("Join a call first")?
            {
                choices.push(json!([m["user"]["id"], m["user"]["username"]]))
            }
        }
        Some("sound") => {
            for sound in r
                .call("GET_SOUNDBOARD_SOUNDS", json!({}))?
                .as_array()
                .context("Sound list unavailable")?
            {
                choices.push(json!([sound["sound_id"], sound["name"], sound["guild_id"]]))
            }
        }
        Some("device" | "mic") => {
            let side = if s["list"] == "mic" || s["side"] == "input" {
                "input"
            } else {
                "output"
            };
            for d in r.voice[side]["available_devices"]
                .as_array()
                .context("Device list unavailable")?
            {
                choices.push(json!([d["id"], d["name"]]))
            }
        }
        _ => bail!("Unknown list"),
    }
    Ok(json!({"list":s["list"],"items":choices}))
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn levels() {
        assert_eq!(
            target(&json!({"amount":10}), &json!(95), Some(2), 100.).unwrap(),
            100.
        );
        assert_eq!(
            target(&json!({"operation":"lower"}), &json!(2), None, 200.).unwrap(),
            0.
        );
        assert_eq!(
            target(
                &json!({"operation":"set","amount":150}),
                &json!(2),
                None,
                200.
            )
            .unwrap(),
            150.
        );
    }
    #[test]
    fn identifiers() {
        for bad in ["", "0", "1/2", "-1", "abc"] {
            assert!(id(&json!({"id":bad}), "id").is_err())
        }
    }
}

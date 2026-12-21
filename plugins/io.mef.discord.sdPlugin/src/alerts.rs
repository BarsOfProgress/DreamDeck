//! Session-only alert metadata. Message text, names and avatars are discarded.
use crate::{actions::id, rpc::Rpc};
use anyhow::{Context, Result, ensure};
use serde_json::{Value as V, json};
use std::{
    collections::HashMap,
    time::{Duration, Instant},
};

#[derive(Default)]
struct Badge {
    count: u32,
    channel: String,
}
#[derive(Default)]
pub struct Alerts {
    pub subscribed: bool,
    badges: HashMap<String, Badge>,
}
impl Alerts {
    pub fn receive(&mut self, data: &V) {
        let Ok(channel) = id(data, "channel_id") else {
            return;
        };
        let server = id(data, "guild_id")
            .or_else(|_| id(&data["message"], "guild_id"))
            .ok();
        for key in std::iter::once("*").chain(server) {
            let b = self.badges.entry(key.into()).or_default();
            b.count = b.count.saturating_add(1);
            b.channel = channel.into();
        }
    }
    pub fn display(&self, key: &str) -> V {
        if !self.subscribed {
            return json!([false, "Auth"]);
        }
        let count = self.badges.get(key).map_or(0, |b| b.count);
        json!([count > 0, count.to_string()])
    }
}
pub fn scope<'a>(kind: &str, s: &'a V) -> Result<&'a str> {
    if kind == "stats" {
        id(s, "server")
    } else {
        Ok("*")
    }
}
pub fn trigger(r: &mut Rpc, scope: &str, s: &V, elapsed: Duration) -> Result<()> {
    let long = elapsed >= Duration::from_millis(600);
    let op = if long {
        s["hold"].as_str().unwrap_or("clear")
    } else {
        s["tap"].as_str().unwrap_or("open")
    };
    if op == "none" {
        return Ok(());
    }
    ensure!(r.alerts.subscribed, "Authorize with notification access");
    if op == "clear" {
        r.alerts.badges.remove(scope);
    } else {
        let channel = &r
            .alerts
            .badges
            .get(scope)
            .context("No recent alerts")?
            .channel;
        r.call("SELECT_TEXT_CHANNEL", json!({"channel_id":channel}))?;
    }
    Ok(())
}

// One bounded worker per visible, opted-in widget. Avoid blocking key releases.
#[derive(Default)]
pub struct Widget {
    started: Option<Instant>,
    worker: Option<std::thread::JoinHandle<Result<u64>>>,
    count: Option<u64>,
}
impl Widget {
    pub fn poll(&mut self, server: &str) -> String {
        if self.worker.as_ref().is_some_and(|w| w.is_finished()) {
            self.count = match self.worker.take().unwrap().join() {
                Ok(Ok(n)) => Some(n),
                _ => {
                    eprintln!("Discord server widget unavailable");
                    None
                }
            };
        }
        if self.worker.is_none() && self.started.is_none_or(|t| t.elapsed().as_secs() >= 120) {
            self.started = Some(Instant::now());
            let url = format!("https://discord.com/api/v10/guilds/{server}/widget.json");
            self.worker = Some(std::thread::spawn(move || {
                let v: V = reqwest::blocking::Client::builder()
                    .timeout(Duration::from_secs(6))
                    .redirect(reqwest::redirect::Policy::none())
                    .build()?
                    .get(url)
                    .send()?
                    .error_for_status()?
                    .json()?;
                v["presence_count"].as_u64().context("No presence count")
            }));
        }
        self.count.map_or_else(|| "—".into(), |n| n.to_string())
    }
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn private_and_guild_counts() {
        let mut a = Alerts {
            subscribed: true,
            ..Default::default()
        };
        a.receive(&json!({"channel_id":"3","message":{"guild_id":"9","content":"private"}}));
        a.receive(&json!({"channel_id":"4"}));
        a.receive(&json!({"channel_id":"invalid"}));
        assert_eq!(a.display("*"), json!([true, "2"]));
        assert_eq!(a.display("9"), json!([true, "1"]));
        assert_eq!(a.display("8"), json!([false, "0"]));
    }
}

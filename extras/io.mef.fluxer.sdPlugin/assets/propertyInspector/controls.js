function connectElgatoStreamDeckSocket(port, uuid, event, info, json) {
  const { action, context, payload } = JSON.parse(json);
  const kind = action.split(".").pop();
  const settings = { ...payload.settings };
  const ws = new WebSocket("ws://127.0.0.1:" + port);
  const status = document.querySelector("output");
  const login = document.querySelector("#auth");
  const send = (event, payload) => {
    if (ws.readyState === 1) {
      ws.send(JSON.stringify({ event, context, action, payload }));
    }
  };
  function add(tag, text = "", parent = document.body) {
    const item = document.createElement(tag);
    item.textContent = text;
    parent.append(item);
    return item;
  }
  function field(name, key, tag = "input") {
    const label = add("label");
    add("span", name, label);
    const control = add(tag, "", label);
    control.value = settings[key] || "";
    control.oninput = () => {
      settings[key] = control.value;
      send("setSettings", settings);
    };
    return control;
  }
  let shortcut, channel, list;
  if (["mute", "deaf", "talk", "video", "disconnect"].includes(kind)) {
    shortcut = field("Shortcut", "shortcut");
    add(
      "p",
      "Match this shortcut in Fluxer → User Settings → Keybinds and enable Global. Clear the field to use the default.",
    );
    if (!["mute", "deaf"].includes(kind)) {
      add("p", "Create this keybind in Fluxer first.");
    }
    if (kind === "talk") add("p", "Hold the key to talk. Release to stop.");
  } else if (kind === "status") {
    const select = field("Presence", "status", "select");
    for (
      const [value, label] of Object.entries({
        online: "Online",
        idle: "Idle",
        dnd: "Do not disturb",
        invisible: "Invisible",
      })
    ) {
      add("option", label, select).value = value;
    }
    select.value = settings.status || "online";
  } else if (kind === "message" || kind === "channel") {
    channel = field(kind === "message" ? "Channel / DM" : "Voice", "channel");
    channel.placeholder = "Choose a channel or enter its ID";
    list = add("datalist");
    list.id = "channels";
    channel.setAttribute("list", list.id);
    if (kind === "message") {
      field("Message", "text").placeholder = "Text to send on key press";
      add(
        "p",
        "Pressing this key sends the saved message immediately. Text is stored in your profile.",
      );
    } else {add(
        "p",
        "Shows participants on the key. Press to open this channel in your browser.",
      );}
  } else {add(
      "p",
      kind === "live"
        ? "Shows when you are sharing your screen. Start and stop sharing inside Fluxer."
        : "Shows unread mentions and DMs. Press to open Fluxer.",
    );}
  login.onclick = () => send("sendToPlugin", { login: true });
  const check = () => send("sendToPlugin", { status: true });
  ws.onopen = () => {
    ws.send(JSON.stringify({ event, uuid }));
    check();
  };
  const timer = setInterval(() => {
    if (document.body.offsetWidth) check();
  }, 4000);
  ws.onclose = () => {
    clearInterval(timer);
    status.textContent = "Gridlock disconnected";
  };
  ws.onmessage = (e) => {
    const data = JSON.parse(e.data).payload;
    if (!data?.status) return;
    status.textContent = data.status;
    login.hidden = data.connected;
    if (shortcut) shortcut.placeholder = data.shortcut;
    if (list) {
      list.replaceChildren();
      for (const c of data.channels) add("option", c.name, list).value = c.id;
    }
  };
}

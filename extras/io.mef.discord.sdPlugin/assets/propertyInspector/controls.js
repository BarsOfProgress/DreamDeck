function connectElgatoStreamDeckSocket(port, uuid, event, info, actionInfo) {
  const { action, context, payload } = JSON.parse(actionInfo);
  const kind = action.split(".").pop();
  const settings = { ...payload.settings };
  const ws = new WebSocket("ws://127.0.0.1:" + port);
  const send = (event, payload) =>
    ws.send(JSON.stringify({ event, context, action, payload }));
  const ask = (payload) => send("sendToPlugin", payload);
  const status = document.querySelector("output");
  const inputs = {};
  const media = ["video", "share"].includes(kind);
  const alerts = ["stats", "alerts"].includes(kind);
  const access = add(document.body, "details");
  add(access, "summary", "Authorization options");
  function scope(label, checked) {
    const row = add(access, "label", label);
    const box = add(row, "input");
    box.type = "checkbox";
    box.checked = checked;
    return box;
  }
  const wantsAlerts = scope("Read notifications", alerts);
  const wantsMedia = scope("Camera and sharing", media);
  document.querySelector("#auth").onclick = () =>
    ask({
      authorize: true,
      media: wantsMedia.checked,
      alerts: wantsAlerts.checked,
    });
  ws.onopen = () => {
    ws.send(JSON.stringify({ event, uuid }));
    ask({ status: true });
  };
  const timer = setInterval(() => {
    if (!document.hidden && ws.readyState === 1) ask({ status: true });
  }, 6000);
  ws.onclose = () => {
    clearInterval(timer);
    status.textContent = "Gridlock disconnected";
  };
  function add(parent, tag, text = "") {
    const el = document.createElement(tag);
    el.textContent = text;
    parent.append(el);
    return el;
  }
  function field(key, title, options) {
    const row = add(document.body, "label");
    add(row, "span", title);
    const input = inputs[key] = add(
      row,
      Array.isArray(options) ? "select" : "input",
    );
    if (Array.isArray(options)) {
      for (const opt of options) {
        input.add(new Option(opt[0].toUpperCase() + opt.slice(1), opt));
      }
      input.value = settings[key] ?? options[0];
    } else if (options === "check") {
      input.type = "checkbox";
      input.checked = !!settings[key];
    } else if (options === "number") {
      input.type = "number";
      input.min = 0;
      input.max = 200;
      input.value = settings[key] ?? 5;
    } else {
      input.placeholder = key === "device" ? "default" : "Paste ID";
      input.value = settings[key] ?? "";
      const btn = add(row, "button", "Browse");
      btn.type = "button";
      btn.onclick = (e) => {
        e.preventDefault();
        ask({
          list: key,
          voice: kind === "voice",
          server: settings.server,
          side: settings.side,
        });
      };
    }
    input.onchange = () => {
      settings[key] = options === "check"
        ? input.checked
        : options === "number"
        ? Math.min(200, Math.max(0, Number(input.value)))
        : input.value.trim();
      send("setSettings", settings);
    };
  }
  let picker;
  ws.onmessage = (e) => {
    const data = JSON.parse(e.data).payload;
    if (data?.status) status.textContent = data.status;
    if (!data?.items) return;
    picker?.remove();
    if (!data.items.length) {
      status.textContent = "No choices available";
      return;
    }
    picker = add(document.body, "select");
    picker.add(new Option("Choose " + data.list, ""));
    for (const [id, name] of data.items) picker.add(new Option(name || id, id));
    picker.onchange = () => {
      if (!picker.selectedIndex) return;
      const [id, , server] = data.items[picker.selectedIndex - 1];
      if (data.list === "sound") {
        inputs.server.value = settings.server = server || "";
      }
      const input = inputs[data.list];
      input.value = id;
      input.onchange();
      picker.remove();
    };
  };
  const note = (text) => add(document.body, "p", text);
  if (["mute", "deaf"].includes(kind)) {
    field("operation", "Action", ["toggle", "on", "off"]);
  }
  if (["voice", "text", "server", "stats", "sound"].includes(kind)) {
    field("server", "Server");
  }
  if (alerts) {
    field("tap", "Tap", ["open", "clear", "none"]);
    field("hold", "Hold", ["clear", "open", "none"]);
    if (kind === "stats") {
      field("online", "Widget", "check");
      note(
        "Widget fetches the online count from Discord every two minutes if enabled on the server.",
      );
    }
    note(
      "Open jumps to the latest alert channel. Clear resets this session’s count. Hold for 0.6 s. Authorize with Read notifications enabled.",
    );
  }
  if (kind === "voice") {
    field("operation", "Action", ["toggle", "join", "leave"]);
    field("move", "Allow move", "check");
    note(
      "Allow move lets this key switch calls. Leave disconnects from any current call.",
    );
  }
  if (["voice", "text"].includes(kind)) field("channel", "Channel");
  if (kind === "sound") {
    field("sound", "Sound");
    note(
      "Leave server blank for built-in sounds. Playback requires a compatible client and a voice call.",
    );
  }
  if (["volume", "device"].includes(kind)) {
    field(
      "side",
      "Audio",
      kind === "device" ? ["output", "input", "both"] : ["output", "input"],
    );
  }
  if (kind === "device") {
    field("device", "Device");
    field("mic", "Input");
    const update = () => {
      inputs.mic.parentElement.style.display = inputs.side.value === "both"
        ? "flex"
        : "none";
    };
    inputs.side.addEventListener("change", update);
    update();
    note(
      "For Both, choose the output under Device and microphone under Input.",
    );
  }
  if (kind === "user") field("user", "User");
  if (["volume", "user"].includes(kind)) {
    field(
      "operation",
      "Key",
      kind === "user"
        ? ["raise", "lower", "set", "mute", "silence", "unmute"]
        : ["raise", "lower", "set"],
    );
    field("amount", "Level / step", "number");
    note(
      "Rotate to adjust by step. Press dial to toggle user mute, mic mute or output deafen.",
    );
  }
  if (kind === "user") {
    note("Mute toggles. Silence always mutes. Unmute restores audio.");
  }
  if (media) {
    note(
      "Authorize here to request camera and sharing permissions. Client support varies.",
    );
  }
  if (["talk", "quiet"].includes(kind)) {
    note(
      (kind === "talk"
        ? "Push to Talk mode uses Discord’s native hold command. Voice Activity uses self-mute. Release stops talking or "
        : "Uses self-mute. Release ") +
        (kind === "talk" ? "mutes" : "unmutes") +
        ". Check your mic if disconnected.",
    );
  }
  if (kind === "notifications") {
    note(
      "Toggles Plasma 6 popups for discord only. Lit means silenced. No Discord login required.",
    );
  }
  if (kind === "server") {
    note("Opens the server using the desktop Discord link handler.");
  }
}

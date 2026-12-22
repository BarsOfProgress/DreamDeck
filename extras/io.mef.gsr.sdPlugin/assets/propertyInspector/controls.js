function connectElgatoStreamDeckSocket(port, uuid, event, info, json) {
  const { context, action, payload } = JSON.parse(json);
  const kind = action.split(".").pop();
  const opts = { ...payload.settings };
  const ws = new WebSocket("ws://127.0.0.1:" + port);
  const send = (event, payload) =>
    ws.send(JSON.stringify({ event, payload, context, action }));
  const by = (q) => document.querySelector(q);
  const select = by("select");
  const mic = ["mic", "talk"].includes(kind);
  const toggle = { toggle: "Toggle", start: "Start only", stop: "Stop only" };
  const modes = {
    record: {
      ...toggle,
      window: "Toggle window recording",
      region: "Toggle region recording",
    },
    stream: toggle,
    replay: toggle,
    save: {
      toggle: "Full replay buffer",
      minute: "Last minute",
      ten: "Last ten minutes",
    },
    shot: {
      toggle: "Configured screen",
      window: "Choose a window",
      region: "Select a region",
    },
    folder: {
      record: "Recordings",
      replay: "Replays",
      screenshot: "Screenshots",
    },
  };
  const tips = {
    record:
      "Uses your recorder settings. Window capture can open a Wayland picker.",
    stream:
      "Starts or stops a live broadcast using the destination configured in GPU Screen Recorder.",
    replay: "The key lights up while the replay buffer is running.",
    pause:
      "Press to pause or resume a regular recording. The recorder does not report pause state.",
    save:
      "Instant Replay must be running. Clip length is limited by the available buffer.",
    shot: "Uses the screenshot settings in GPU Screen Recorder.",
    overlay: "Show or hide the overlay. Launches the recorder UI if needed.",
    reload: "Ask the running recorder to reload its saved configuration.",
    folder: "Open the configured output directory in your file manager.",
    mic:
      "Choose a recorder input during active capture. Red means muted. Only that input’s recorder streams are affected.",
    talk:
      "Mute the selected recorder input first. Hold to speak and release to mute. Check mute after a crash.",
  };
  by("p").textContent = tips[kind];
  function choices(values, field) {
    by("label").hidden = false;
    by("span").textContent = field === "source"
      ? "Input"
      : kind === "save"
      ? "Duration"
      : kind === "folder"
      ? "Folder"
      : "Action";
    select.replaceChildren();
    for (const [id, label] of Object.entries(values)) {
      select.add(new Option(label, id));
    }
    select.value = opts[field] ?? Object.keys(values)[0];
    select.onchange = () => {
      opts[field] = select.value;
      send("setSettings", opts);
    };
  }
  if (modes[kind]) choices(modes[kind], "mode");
  let previous;
  ws.onmessage = (e) => {
    const data = JSON.parse(e.data).payload;
    if (!data?.status) return;
    by("output").textContent = data.status;
    by("#error").textContent = data.error;
    if (mic && previous !== JSON.stringify(data.sources)) {
      previous = JSON.stringify(data.sources);
      const values = { "": "Select recorder input", ...data.sources };
      if (opts.source && !Object.hasOwn(values, opts.source)) {
        values[opts.source] = "Saved input unavailable";
      }
      choices(values, "source");
    }
  };
  const ask = () => send("sendToPlugin", { status: true });
  ws.onopen = () => {
    ws.send(JSON.stringify({ event, uuid }));
    ask();
  };
  const timer = setInterval(() => {
    if (ws.readyState === 1 && document.body.offsetWidth) ask();
  }, 1800);
  ws.onclose = () => {
    clearInterval(timer);
    by("output").textContent = "Disconnected";
  };
}

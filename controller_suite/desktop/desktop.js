(function () {
  "use strict";

  const $ = (selector) => document.querySelector(selector);
  const eventLog = [];
  const diagnostics = [];
  const packets = [];
  const state = {
    device: null,
    server: null,
    swingCharacteristic: null,
    hitCharacteristic: null,
    lastDeviceId: "",
    packetCount: 0,
    lastPacketAt: 0,
    scanTimer: null,
    toastTimer: null
  };

  function logDiagnostic(message, isError = false) {
    const time = new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit", second: "2-digit" });
    diagnostics.unshift({ time, message, isError });
    diagnostics.splice(100);
    renderDiagnostics();
  }

  function renderDiagnostics() {
    const list = $("#diagnostic-list");
    list.replaceChildren(...diagnostics.map((entry) => {
      const item = document.createElement("li");
      item.textContent = `${entry.time}  ${entry.message}`;
      if (entry.isError) item.style.color = "#ef7774";
      return item;
    }));
  }

  function toast(message) {
    const element = $("#toast");
    element.textContent = message;
    element.classList.add("visible");
    clearTimeout(state.toastTimer);
    state.toastTimer = setTimeout(() => element.classList.remove("visible"), 2800);
  }

  function setConnected(connected, name = "") {
    document.body.classList.toggle("connected", connected);
    $("#header-light").classList.toggle("online", connected);
    $("#sidebar-light").classList.toggle("online", connected);
    $("#header-status").textContent = connected ? "CONNECTED" : "OFFLINE";
    $("#sidebar-status").textContent = connected ? `Linked · ${name || "mobile"}` : "No controller linked";
    $("#connection-badge").textContent = connected ? "CONNECTED" : "DISCONNECTED";
    $("#connection-badge").classList.toggle("online", connected);
    $("#device-name").textContent = connected ? name : "No device selected";
    $("#disconnect").disabled = !connected;
    $("#send-hit").disabled = !connected;
    $("#hit-state").textContent = connected ? "Send only after the game reports confirmed contact." : "Available when a controller is connected.";
    $("#diagnostic-badge").textContent = connected ? "CONNECTED" : "OFFLINE";
    $("#diagnostic-badge").classList.toggle("online", connected);
    $("#diagnostic-device").textContent = connected ? name : "Not connected";
    $("#reconnect").disabled = !state.lastDeviceId;
  }

  function showView(name) {
    document.querySelectorAll(".view").forEach((view) => view.classList.toggle("active", view.id === name));
    document.querySelectorAll(".side-link").forEach((link) => link.classList.toggle("active", link.dataset.view === name));
    $("#page-title").textContent = document.querySelector(`.side-link[data-view="${name}"]`)?.textContent.trim().slice(2) || "Dashboard";
  }

  function addEvent(type, detail) {
    const entry = { time: new Date(), type, detail };
    eventLog.unshift(entry);
    if ($("#event-retention").checked) eventLog.splice(100);
    const list = $("#event-list");
    const item = document.createElement("li");
    item.innerHTML = "";
    const time = document.createElement("span");
    time.className = "event-time";
    time.textContent = $("#timestamps").checked ? entry.time.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit", second: "2-digit" }) : "SESSION";
    const kind = document.createElement("span");
    kind.className = "event-type";
    kind.textContent = type;
    const message = document.createElement("span");
    message.className = "event-detail";
    message.textContent = detail;
    item.append(time, kind, message);
    if (list.querySelector(".empty-event")) list.replaceChildren();
    list.prepend(item);
    while (list.children.length > 10) list.lastElementChild.remove();
  }

  function updateTelemetry(packet) {
    state.packetCount += 1;
    state.lastPacketAt = Date.now();
    $("#packet-count").textContent = `${state.packetCount} packets`;
    $("#diagnostic-count").textContent = String(state.packetCount);
    $("#telemetry-age").textContent = "Just now";
    $("#diagnostic-packet").textContent = new Date().toLocaleTimeString();
    $("#rotation").innerHTML = `${Math.round(packet.rotation)}<small> deg/s</small>`;
    $("#direction").textContent = `${Math.round(packet.direction)}°`;
    $("#acceleration").textContent = `${packet.acceleration.toFixed(2)} g`;
    $("#monitor-rotation").textContent = Math.round(packet.rotation);
    $("#monitor-direction").innerHTML = `${Math.round(packet.direction)}<small>°</small>`;
    $("#monitor-acceleration").innerHTML = `${packet.acceleration.toFixed(2)}<small> g</small>`;
    $("#monitor-meter").style.width = `${Math.min(100, packet.rotation / 12)}%`;
    packets.unshift({ time: new Date(), type: packet.type, rotation: packet.rotation, direction: packet.direction, power: packet.power ?? 0 });
    packets.splice(30);
    renderPacketTable();
  }

  function renderPacketTable() {
    const body = $("#packet-table");
    if (!packets.length) return;
    body.replaceChildren(...packets.slice(0, 15).map((packet) => {
      const row = document.createElement("tr");
      const values = [
        $("#timestamps").checked ? packet.time.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit", second: "2-digit" }) : "SESSION",
        packet.type,
        `${Math.round(packet.rotation)} deg/s`,
        `${Math.round(packet.direction)}°`,
        `${packet.power}%`
      ];
      values.forEach((value) => {
        const cell = document.createElement("td");
        cell.textContent = value;
        row.append(cell);
      });
      return row;
    }));
  }

  function handleFrame(event) {
    let packet;
    try { packet = window.RCProtocol.decodeFrame(event.target.value); }
    catch (error) {
      logDiagnostic(`Invalid BLE frame: ${error.message}`, true);
      return;
    }
    if (packet.type === "SWING") {
      $("#power").textContent = packet.power;
      $("#power-ring").style.borderTopColor = packet.power > 65 ? "#edc76c" : "#57df9b";
      $("#last-swing").textContent = `#${packet.sequence}`;
      $("#monitor-power").innerHTML = `${packet.power}<small>%</small>`;
      $("#power-meter").style.width = `${packet.power}%`;
      addEvent("SWING", `${Math.round(packet.rotation)} deg/s · ${packet.power}% power · ${Math.round(packet.direction)}°`);
      logDiagnostic(`SWING seq=${packet.sequence} rotation=${Math.round(packet.rotation)} power=${packet.power}%`);
      updateTelemetry(packet);
    } else if (packet.type === "TELEMETRY") {
      updateTelemetry({ ...packet, power: Number($("#power").textContent) || 0 });
    } else if (packet.type === "HIT") {
      addEvent("HIT ACK", `Phone acknowledged grade ${packet.grade}`);
      logDiagnostic(`Phone acknowledged HIT sequence ${packet.sequence}`);
    }
  }

  async function connectToDevice(device) {
    try {
      state.device = device;
      state.lastDeviceId = device.id || "";
      device.addEventListener("gattserverdisconnected", onDisconnected);
      $("#scan-message").textContent = "Connecting to phone…";
      logDiagnostic(`Connecting to ${device.name || "Bluetooth device"}`);
      state.server = await device.gatt.connect();
      const service = await state.server.getPrimaryService(window.RCProtocol.serviceUuid);
      state.swingCharacteristic = await service.getCharacteristic(window.RCProtocol.swingUuid);
      state.hitCharacteristic = await service.getCharacteristic(window.RCProtocol.hitUuid);
      await state.swingCharacteristic.startNotifications();
      state.swingCharacteristic.addEventListener("characteristicvaluechanged", handleFrame);
      setConnected(true, device.name || "RC3D Bat Controller");
      addEvent("CONNECTED", device.name || "RC3D Bat Controller");
      logDiagnostic(`GATT subscribed to ${window.RCProtocol.swingUuid}`);
      toast("Controller linked over Bluetooth LE");
      showView("dashboard");
    } catch (error) {
      logDiagnostic(`Connection failed: ${error.message}`, true);
      toast(`Connection failed: ${error.message}`);
      await disconnectDevice(false);
    }
  }

  function onDisconnected() {
    setConnected(false);
    addEvent("DISCONNECTED", "Bluetooth link closed");
    logDiagnostic("GATT connection closed");
    toast("Phone disconnected");
  }

  async function disconnectDevice(userInitiated = true) {
    try {
      if (state.swingCharacteristic) {
        state.swingCharacteristic.removeEventListener("characteristicvaluechanged", handleFrame);
      }
      if (state.device?.gatt?.connected) state.device.gatt.disconnect();
    } catch (error) {
      logDiagnostic(`Disconnect warning: ${error.message}`, true);
    }
    state.swingCharacteristic = null;
    state.hitCharacteristic = null;
    state.server = null;
    state.device = null;
    setConnected(false);
    if (userInitiated) logDiagnostic("User disconnected controller");
  }

  async function startScan() {
    if (!navigator.bluetooth) {
      toast("This Electron build does not expose Web Bluetooth on this Windows system.");
      logDiagnostic("navigator.bluetooth unavailable; check Windows Bluetooth adapter and Electron build", true);
      return;
    }
    try {
      $("#scan-message").textContent = "Choose the phone from the Bluetooth picker…";
      $("#scan-indicator").classList.add("scanning");
      $(".radar").classList.add("scanning");
      $("#scan-button").disabled = true;
      $("#scan-button").textContent = "Bluetooth picker open";
      $("#cancel-scan").classList.remove("hidden");
      logDiagnostic("Starting Bluetooth LE device selection");
      const device = await navigator.bluetooth.requestDevice({
        filters: [{ services: [window.RCProtocol.serviceUuid] }],
        optionalServices: [window.RCProtocol.serviceUuid]
      });
      await connectToDevice(device);
    } catch (error) {
      if (error.name !== "NotFoundError") {
        logDiagnostic(`Bluetooth selection failed: ${error.message}`, true);
        toast(error.message || "Bluetooth selection failed");
      } else {
        logDiagnostic("Bluetooth device selection cancelled");
      }
    } finally {
      finishScan();
    }
  }

  function finishScan() {
    $("#scan-indicator").classList.remove("scanning");
    $(".radar").classList.remove("scanning");
    $("#scan-button").disabled = false;
    $("#scan-button").textContent = "Scan for controller";
    $("#cancel-scan").classList.add("hidden");
    if (!state.device) $("#scan-message").textContent = "Ready to scan";
  }

  async function sendHit() {
    if (!state.hitCharacteristic) return toast("Connect a phone before sending a HIT event");
    const sequence = (Number($("#last-swing").textContent.replace("#", "")) || 0) & 0xff;
    const grade = Number($("#hit-grade").value);
    try {
      await state.hitCharacteristic.writeValue(window.RCProtocol.encodeHit(sequence, grade));
      addEvent("HIT SENT", `Grade ${grade} · sequence ${sequence}`);
      logDiagnostic(`Sent HIT sequence=${sequence} grade=${grade}`);
      toast("HIT event delivered to phone");
    } catch (error) {
      logDiagnostic(`HIT write failed: ${error.message}`, true);
      toast(`HIT write failed: ${error.message}`);
    }
  }

  document.querySelectorAll(".side-link").forEach((button) => button.addEventListener("click", () => showView(button.dataset.view)));
  document.querySelectorAll("[data-go]").forEach((button) => button.addEventListener("click", () => showView(button.dataset.go)));
  $("#primary-connect").addEventListener("click", () => { showView("connect"); startScan(); });
  $("#scan-button").addEventListener("click", startScan);
  $("#cancel-scan").addEventListener("click", () => window.desktopHost?.cancelSelection());
  $("#close-modal").addEventListener("click", () => $("#device-modal").classList.add("hidden"));
  $("#disconnect").addEventListener("click", () => disconnectDevice());
  $("#send-hit").addEventListener("click", sendHit);
  $("#clear-events").addEventListener("click", () => {
    eventLog.length = 0;
    $("#event-list").innerHTML = '<li class="empty-event">Events appear when the controller sends motion data.</li>';
  });
  $("#clear-diagnostics").addEventListener("click", () => { diagnostics.length = 0; renderDiagnostics(); });
  $("#timestamps").addEventListener("change", renderPacketTable);
  $("#reconnect").addEventListener("click", async () => {
    const devices = await navigator.bluetooth?.getDevices?.();
    const device = devices?.find((item) => item.id === state.lastDeviceId);
    if (device) await connectToDevice(device);
    else toast("No previously authorized device. Scan and select the phone again.");
  });

  $("#pairing-confirm").addEventListener("click", () => {
    window.desktopHost?.respondPairing({ confirmed: true, pin: $("#pairing-pin").textContent || undefined });
    $("#pairing-modal").classList.add("hidden");
  });
  $("#pairing-deny").addEventListener("click", () => {
    window.desktopHost?.respondPairing({ confirmed: false });
    $("#pairing-modal").classList.add("hidden");
  });

  window.desktopHost?.on("bluetooth:devices", (devices) => {
    const list = $("#modal-devices");
    list.replaceChildren(...devices.map((device) => {
      const button = document.createElement("button");
      button.className = "device-option";
      const name = document.createElement("span");
      name.textContent = device.name;
      const detail = document.createElement("small");
      detail.textContent = "Bluetooth LE";
      button.append(name, detail);
      button.addEventListener("click", () => {
        window.desktopHost?.selectDevice(device.id);
        $("#device-modal").classList.add("hidden");
      });
      return button;
    }));
    if (devices.length) {
      $("#modal-message").textContent = "Choose a nearby Bluetooth device to connect.";
      $("#device-modal").classList.remove("hidden");
    }
  });
  window.desktopHost?.on("bluetooth:scan-status", (message) => { $("#modal-message").textContent = message; });
  window.desktopHost?.on("bluetooth:pairing", (request) => {
    $("#pairing-copy").textContent = request.kind === "confirmPin" ? "Confirm that this PIN matches the one shown on your phone." : "Confirm this Bluetooth pairing request.";
    $("#pairing-pin").textContent = request.pin || "";
    $("#pairing-modal").classList.remove("hidden");
  });

  setConnected(false);
  logDiagnostic("Desktop controller started");
  setInterval(() => {
    if (state.lastPacketAt) {
      const elapsed = Math.floor((Date.now() - state.lastPacketAt) / 1000);
      $("#telemetry-age").textContent = elapsed < 2 ? "Just now" : `${elapsed}s ago`;
    }
  }, 1000);
})();
(function () {
  "use strict";

  const $ = (selector) => document.querySelector(selector);
  const historyKey = "rc3d.standalone.sessions";
  let connected = false;
  let sessionStarted = 0;

  function renderHistory() {
    const records = JSON.parse(localStorage.getItem(historyKey) || "[]");
    const list = $("#history-list");
    if (!records.length) {
      list.innerHTML = '<li class="empty">No sessions recorded yet.</li>';
      return;
    }
    list.replaceChildren(...records.map((record) => {
      const item = document.createElement("li");
      item.textContent = `${new Date(record.start).toLocaleString()} · ${record.seconds}s`;
      return item;
    }));
  }

  function setConnection(value, message) {
    connected = value;
    $("#connection-state").textContent = value ? "Desktop connected" : "Not connected";
    $("#connection-light").classList.toggle("online", value);
    $("#connect").disabled = value;
    $("#disconnect").disabled = !value;
    if (value) {
      sessionStarted = Date.now();
      $("#status").textContent = message;
    } else {
      if (sessionStarted) {
        const records = JSON.parse(localStorage.getItem(historyKey) || "[]");
        records.unshift({ start: sessionStarted, seconds: Math.round((Date.now() - sessionStarted) / 1000) });
        localStorage.setItem(historyKey, JSON.stringify(records.slice(0, 5)));
        sessionStarted = 0;
        renderHistory();
      }
      $("#status").textContent = message || "Disconnected. You can advertise again to reconnect.";
    }
  }

  $("#connect").addEventListener("click", () => {
    if (!window.AndroidBridge) {
      $("#status").textContent = "Open this controller in the Android app to use Bluetooth.";
      return;
    }
    $("#status").textContent = "Requesting Bluetooth permissions and starting advertising…";
    window.AndroidBridge.startAdvertising();
  });
  $("#disconnect").addEventListener("click", () => window.AndroidBridge?.disconnect());
  $("#calibrate").addEventListener("click", () => {
    window.AndroidBridge?.calibrate();
    $("#status").textContent = "Neutral grip captured. Hold steady briefly before swinging.";
  });
  $("#sensitivity").addEventListener("input", (event) => {
    const value = Number(event.target.value);
    $("#sensitivity-value").value = `${value.toFixed(1)}×`;
    localStorage.setItem("rc3d.standalone.sensitivity", String(value));
    window.AndroidBridge?.setSensitivity(value);
  });
  $("#vibration").addEventListener("change", (event) => {
    localStorage.setItem("rc3d.standalone.vibration", String(event.target.checked));
    window.AndroidBridge?.setVibrationEnabled(event.target.checked);
  });
  $("#clear-history").addEventListener("click", () => {
    localStorage.removeItem(historyKey);
    renderHistory();
  });

  window.ControllerUI = {
    onNativeEvent(kind, data) {
      if (kind === "bluetooth") {
        $("#bluetooth").textContent = data.message.toUpperCase();
      } else if (kind === "status" || kind === "advertising") {
        $("#status").textContent = data.message;
      } else if (kind === "connection") {
        const isConnected = data.message.startsWith("Connected to ");
        setConnection(isConnected, data.message);
        if (!isConnected && data.message.includes("reconnect")) $("#status").textContent = data.message;
      } else if (kind === "motion") {
        $("#rotation").innerHTML = `${Math.round(data.rotation)}<small> deg/s</small>`;
        $("#power").textContent = `${data.power}%`;
        $("#direction").textContent = `${Math.round(data.direction)}°`;
        $("#acceleration").textContent = `${(data.acceleration / 9.80665).toFixed(2)} g`;
        $("#meter").style.width = `${Math.min(100, data.rotation / 12)}%`;
        $("#motion-state").textContent = data.active ? "SWING" : "READY";
        $("#sensor-state").textContent = "Accelerometer and gyroscope active";
      } else if (kind === "swing") {
        $("#last-event").textContent = `Swing ${data.sequence} · ${data.power}% power · ${data.direction}°`;
      } else if (kind === "hit") {
        $("#last-event").textContent = `HIT confirmed · grade ${data.grade}`;
      } else if (kind === "diagnostic") {
        $("#sensor-state").textContent = data.message;
      }
    }
  };

  const sensitivity = Number(localStorage.getItem("rc3d.standalone.sensitivity") || 1);
  $("#sensitivity").value = String(sensitivity);
  $("#sensitivity-value").value = `${sensitivity.toFixed(1)}×`;
  const vibration = localStorage.getItem("rc3d.standalone.vibration");
  if (vibration !== null) $("#vibration").checked = vibration === "true";
  if (window.AndroidBridge) {
    window.AndroidBridge.setSensitivity(sensitivity);
    window.AndroidBridge.setVibrationEnabled($("#vibration").checked);
    $("#bluetooth").textContent = window.AndroidBridge.getBluetoothStatus().toUpperCase();
  }
  renderHistory();
})();
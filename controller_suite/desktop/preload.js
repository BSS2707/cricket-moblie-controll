"use strict";

const { contextBridge, ipcRenderer } = require("electron");

contextBridge.exposeInMainWorld("desktopHost", {
  on(channel, listener) {
    const allowed = new Set([
      "bluetooth:devices",
      "bluetooth:scan-status",
      "bluetooth:pairing"
    ]);
    if (!allowed.has(channel) || typeof listener !== "function") return () => {};
    const wrapped = (_event, payload) => listener(payload);
    ipcRenderer.on(channel, wrapped);
    return () => ipcRenderer.removeListener(channel, wrapped);
  },
  selectDevice(deviceId) { ipcRenderer.send("bluetooth:select-device", deviceId); },
  cancelSelection() { ipcRenderer.send("bluetooth:cancel-selection"); },
  respondPairing(response) { ipcRenderer.send("bluetooth:pairing-response", response); }
});
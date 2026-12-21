"use strict";

const { app, BrowserWindow, session } = require("electron");
const path = require("node:path");

let mainWindow;
let selectionCallback;
let pairingCallback;

function sendToRenderer(channel, payload) {
  if (mainWindow && !mainWindow.isDestroyed()) mainWindow.webContents.send(channel, payload);
}

function createWindow() {
  mainWindow = new BrowserWindow({
    width: 1440,
    height: 920,
    minWidth: 980,
    minHeight: 700,
    backgroundColor: "#080f19",
    title: "REAL CRICKET 3D Controller",
    webPreferences: {
      preload: path.join(__dirname, "preload.js"),
      contextIsolation: true,
      nodeIntegration: false,
      sandbox: true
    }
  });

  mainWindow.webContents.on("select-bluetooth-device", (event, devices, callback) => {
    event.preventDefault();
    selectionCallback = callback;
    const available = devices.map((device) => ({
      id: device.deviceId,
      name: device.deviceName || "Bluetooth device"
    }));
    sendToRenderer("bluetooth:devices", available);
    if (!available.length) sendToRenderer("bluetooth:scan-status", "Scanning for nearby Bluetooth controllers…");
  });

  const permissions = mainWindow.webContents.session;
  permissions.setPermissionCheckHandler((_contents, permission) => permission === "bluetooth");
  permissions.setPermissionRequestHandler((_contents, permission, callback) => {
    callback(permission === "bluetooth");
  });
  permissions.setBluetoothPairingHandler((details, callback) => {
    pairingCallback = callback;
    sendToRenderer("bluetooth:pairing", {
      kind: details.pairingKind,
      pin: details.pin || "",
      deviceId: details.deviceId
    });
  });

  mainWindow.loadFile(path.join(__dirname, "index.html"));
  mainWindow.on("closed", () => {
    selectionCallback?.("");
    selectionCallback = null;
    mainWindow = null;
  });
}

app.whenReady().then(() => {
  session.defaultSession.setPermissionCheckHandler((_contents, permission) => permission === "bluetooth");
  session.defaultSession.setPermissionRequestHandler((_contents, permission, callback) => {
    callback(permission === "bluetooth");
  });
  createWindow();
  app.on("activate", () => {
    if (BrowserWindow.getAllWindows().length === 0) createWindow();
  });
});

app.on("window-all-closed", () => {
  if (process.platform !== "darwin") app.quit();
});

app.on("before-quit", () => {
  selectionCallback?.("");
  pairingCallback?.({ confirmed: false });
});

const { ipcMain } = require("electron");
ipcMain.on("bluetooth:select-device", (_event, deviceId) => {
  selectionCallback?.(deviceId || "");
  selectionCallback = null;
});
ipcMain.on("bluetooth:cancel-selection", () => {
  selectionCallback?.("");
  selectionCallback = null;
});
ipcMain.on("bluetooth:pairing-response", (_event, response) => {
  pairingCallback?.(response);
  pairingCallback = null;
});
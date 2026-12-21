package com.realcricket.standalone

import android.Manifest
import android.app.Activity
import android.bluetooth.BluetoothAdapter
import android.bluetooth.BluetoothManager
import android.content.Context
import android.content.pm.PackageManager
import android.hardware.Sensor
import android.hardware.SensorEvent
import android.hardware.SensorEventListener
import android.hardware.SensorManager
import android.os.Build
import android.os.Bundle
import android.os.Handler
import android.os.Looper
import android.os.VibrationEffect
import android.os.Vibrator
import android.os.VibratorManager
import android.view.WindowManager
import android.webkit.JavascriptInterface
import android.webkit.WebChromeClient
import android.webkit.WebView
import android.webkit.WebViewClient
import org.json.JSONObject
import kotlin.math.roundToInt

class MainActivity : Activity(), SensorEventListener {
    private lateinit var webView: WebView
    private lateinit var sensorManager: SensorManager
    private lateinit var peripheral: BlePeripheral
    private val motion = MotionEngine()
    private val handler = Handler(Looper.getMainLooper())
    private var vibrationEnabled = true
    private var lastTelemetryAt = 0L
    private var lastSwingSequence = 0

    private val sampleTask = object : Runnable {
        override fun run() {
            val now = System.currentTimeMillis()
            val snapshot = motion.snapshot(now)
            notifyPage("motion", JSONObject()
                .put("acceleration", snapshot.acceleration)
                .put("rotation", snapshot.rotation)
                .put("direction", snapshot.direction)
                .put("power", snapshot.power)
                .put("active", snapshot.active))

            if (snapshot.swingSequence != lastSwingSequence) {
                lastSwingSequence = snapshot.swingSequence
                peripheral.sendSwing(snapshot.rotation, snapshot.direction, snapshot.power, snapshot.shotFlags)
                notifyPage("swing", JSONObject()
                    .put("speed", snapshot.rotation.roundToInt())
                    .put("direction", snapshot.direction.roundToInt())
                    .put("power", snapshot.power)
                    .put("sequence", snapshot.swingSequence))
            }
            if (now - lastTelemetryAt >= 200) {
                peripheral.sendTelemetry(snapshot.acceleration, snapshot.rotation, snapshot.direction)
                lastTelemetryAt = now
            }
            handler.postDelayed(this, 50)
        }
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        window.addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
        window.statusBarColor = android.graphics.Color.rgb(8, 15, 25)
        sensorManager = getSystemService(Context.SENSOR_SERVICE) as SensorManager
        peripheral = BlePeripheral(this, ::notifyStatus, ::onHit)

        webView = WebView(this).apply {
            settings.javaScriptEnabled = true
            settings.domStorageEnabled = true
            settings.allowFileAccess = true
            settings.allowContentAccess = false
            webViewClient = WebViewClient()
            webChromeClient = WebChromeClient()
            addJavascriptInterface(ControllerBridge(), "AndroidBridge")
            setBackgroundColor(android.graphics.Color.rgb(8, 15, 25))
            loadUrl("file:///android_asset/index.html")
        }
        setContentView(webView)
    }

    override fun onResume() {
        super.onResume()
        listOf(Sensor.TYPE_ACCELEROMETER, Sensor.TYPE_GYROSCOPE).forEach { type ->
            sensorManager.getDefaultSensor(type)?.let {
                sensorManager.registerListener(this, it, SensorManager.SENSOR_DELAY_GAME)
            }
        }
        handler.post(sampleTask)
        notifyStatus("bluetooth", bluetoothStatus())
    }

    override fun onPause() {
        handler.removeCallbacks(sampleTask)
        sensorManager.unregisterListener(this)
        super.onPause()
    }

    override fun onDestroy() {
        peripheral.close()
        webView.removeJavascriptInterface("AndroidBridge")
        webView.destroy()
        super.onDestroy()
    }

    override fun onSensorChanged(event: SensorEvent) = motion.accept(event)
    override fun onAccuracyChanged(sensor: Sensor?, accuracy: Int) = Unit

    private fun bluetoothAdapter(): BluetoothAdapter? =
        (getSystemService(Context.BLUETOOTH_SERVICE) as BluetoothManager).adapter

    private fun bluetoothStatus(): String = when {
        bluetoothAdapter() == null -> "Bluetooth hardware unavailable"
        !bluetoothAdapter()!!.isEnabled -> "Bluetooth is off · enable it in Android settings"
        else -> "Bluetooth is on"
    }

    private fun startAdvertising() {
        val adapter = bluetoothAdapter()
        if (adapter == null) {
            notifyStatus("status", "This phone has no Bluetooth adapter")
            return
        }
        if (!adapter.isEnabled) {
            notifyStatus("status", "Turn Bluetooth on in Android settings, then reconnect")
            notifyStatus("bluetooth", bluetoothStatus())
            return
        }
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.S) {
            val missing = arrayOf(Manifest.permission.BLUETOOTH_ADVERTISE, Manifest.permission.BLUETOOTH_CONNECT)
                .filter { checkSelfPermission(it) != PackageManager.PERMISSION_GRANTED }
            if (missing.isNotEmpty()) {
                requestPermissions(missing.toTypedArray(), REQUEST_BLUETOOTH)
                return
            }
        }
        peripheral.startAdvertising()
    }

    @Deprecated("Permission result callback used for Android BLE runtime permission")
    override fun onRequestPermissionsResult(requestCode: Int, permissions: Array<out String>, results: IntArray) {
        super.onRequestPermissionsResult(requestCode, permissions, results)
        if (requestCode == REQUEST_BLUETOOTH) {
            if (results.isNotEmpty() && results.all { it == PackageManager.PERMISSION_GRANTED }) startAdvertising()
            else notifyStatus("status", "Bluetooth permissions are required to advertise the controller")
        }
    }

    private fun onHit(grade: Int, sequence: Int) {
        notifyPage("hit", JSONObject().put("grade", grade).put("sequence", sequence))
        if (!vibrationEnabled) return
        val vibrator = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.S)
            (getSystemService(Context.VIBRATOR_MANAGER_SERVICE) as VibratorManager).defaultVibrator
        else @Suppress("DEPRECATION") (getSystemService(Context.VIBRATOR_SERVICE) as Vibrator)
        if (vibrator.hasVibrator()) {
            val duration = if (grade >= 2) 70L else 35L
            vibrator.vibrate(VibrationEffect.createOneShot(duration, VibrationEffect.DEFAULT_AMPLITUDE))
        }
    }

    private fun notifyStatus(kind: String, message: String) = notifyPage(kind, JSONObject().put("message", message))

    private fun notifyPage(kind: String, payload: JSONObject) {
        if (!::webView.isInitialized) return
        val script = "window.ControllerUI && window.ControllerUI.onNativeEvent(${JSONObject.quote(kind)}, ${payload})"
        runOnUiThread { webView.evaluateJavascript(script, null) }
    }

    inner class ControllerBridge {
        @JavascriptInterface fun startAdvertising() = runOnUiThread { this@MainActivity.startAdvertising() }
        @JavascriptInterface fun disconnect() = runOnUiThread { peripheral.stopAdvertising() }
        @JavascriptInterface fun calibrate() = motion.calibrate()
        @JavascriptInterface fun setSensitivity(value: Float) = motion.setSensitivity(value)
        @JavascriptInterface fun setVibrationEnabled(value: Boolean) { vibrationEnabled = value }
        @JavascriptInterface fun getBluetoothStatus(): String = bluetoothStatus()
    }

    companion object { private const val REQUEST_BLUETOOTH = 410 }
}
package com.realcricket.controller

import android.app.Activity
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.graphics.Color
import android.graphics.Typeface
import android.graphics.drawable.GradientDrawable
import android.hardware.*
import android.os.*
import android.view.Gravity
import android.view.View
import android.view.WindowManager
import android.widget.*
import org.json.JSONObject

class MainActivity : Activity(), SensorEventListener {
    private lateinit var sensors: SensorManager
    private val tracker = MotionTracker()
    private val handler = Handler(Looper.getMainLooper())
    private lateinit var link: ControllerLink
    private lateinit var bluetooth: BluetoothLink
    private lateinit var picker: BluetoothPicker
    private lateinit var statusText: TextView
    private lateinit var motionText: TextView
    private lateinit var address: EditText
    private val prefs by lazy { getSharedPreferences("controller", Context.MODE_PRIVATE) }
    private val seen = LinkedHashSet<String>()
    private var vibrationEnabled = true
    private var lastPing = 0L
    private val tick = object : Runnable {
        override fun run() {
            val now = SystemClock.elapsedRealtime()
            val m = tracker.sample(now)
            motionText.text = if (m.active) "${m.shot}  ·  ${(m.speed*100).toInt()}%" else "Ready for swing"
            val packet=JSONObject().put("type","MOTION_UPDATE").put("speed",m.speed.toDouble())
                .put("direction",m.direction.toDouble()).put("loft",m.loft.toDouble())
                .put("shot",m.shot).put("active",m.active).put("swing",m.swing)
            link.send(packet); bluetooth.send(packet)
            if (now-lastPing > 3000) {
                val ping=JSONObject().put("type","PING").put("time",System.currentTimeMillis())
                link.send(ping); bluetooth.send(ping)
                lastPing = now
            }
            handler.postDelayed(this,33)
        }
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        window.addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
        window.statusBarColor = Color.parseColor("#101D30")
        sensors = getSystemService(Context.SENSOR_SERVICE) as SensorManager
        vibrationEnabled = prefs.getBoolean("vibration",true)
        tracker.sensitivity = prefs.getFloat("sensitivity",1f)
        link = ControllerLink({ if (::statusText.isInitialized) statusText.text = it }, ::onHit)
        bluetooth = BluetoothLink({ if (::statusText.isInitialized) statusText.text = it }, ::onHit)
        picker = BluetoothPicker(this) { device ->
            link.disconnect(); seen.clear(); bluetooth.connect(device)
        }
        buildScreen()
    }

    private fun dp(n: Int) = (n*resources.displayMetrics.density+.5f).toInt()
    private fun label(t: String, size: Float, color: String): TextView = TextView(this).apply {
        text = t; textSize = size; setTextColor(Color.parseColor(color))
        setPadding(0,dp(5),0,dp(5))
    }
    private fun button(t: String, action: () -> Unit): Button = Button(this).apply {
        text = t; isAllCaps = false; setTextColor(Color.WHITE)
        background = GradientDrawable().apply { setColor(Color.parseColor("#176646")); cornerRadius=dp(10).toFloat() }
        setOnClickListener { action() }
    }

    private fun buildScreen() {
        val scroll = ScrollView(this).apply { setBackgroundColor(Color.parseColor("#101D30")) }
        val column = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(dp(22),dp(20),dp(22),dp(24))
        }
        scroll.addView(column)
        fun row(v: View) { column.addView(v, LinearLayout.LayoutParams(-1,-2).apply { bottomMargin=dp(8) }) }
        row(label("REAL CRICKET",13f,"#43D88C").apply { typeface=Typeface.DEFAULT_BOLD })
        row(label("Motion Controller",29f,"#FFFFFF").apply { typeface=Typeface.DEFAULT_BOLD })
        row(label("Hold the phone securely with both hands. Use short, gentle swings and keep space around you.",15f,"#B5C7D9"))
        statusText = label("Disconnected",16f,"#43D88C"); row(statusText)
        address = EditText(this).apply {
            hint = "ws://192.168.1.10:8765"; setTextColor(Color.WHITE)
            setHintTextColor(Color.GRAY); setSingleLine()
            setText(prefs.getString("address",""))
        }; row(address)
        row(button("Connect to PC") { connect(address.text.toString().trim()) })
        row(button("Scan PC QR code") { openScanner() })
        row(button("Connect via Bluetooth") { link.disconnect(); bluetooth.disconnect(); picker.show() })
        row(button("Disconnect") { link.disconnect(); bluetooth.disconnect() })
        motionText = label("Ready for swing",20f,"#F4BB57"); motionText.gravity=Gravity.CENTER; row(motionText)
        row(button("Calibrate neutral position") {
            tracker.calibrate()
            Toast.makeText(this,"Hold still in your batting position",Toast.LENGTH_SHORT).show()
        })
        row(label("Swing sensitivity",16f,"#FFFFFF"))
        row(SeekBar(this).apply {
            max=150; progress=((tracker.sensitivity-.5f)*100).toInt()
            setOnSeekBarChangeListener(object : SeekBar.OnSeekBarChangeListener {
                override fun onProgressChanged(bar: SeekBar?, value: Int, user: Boolean) {
                    tracker.sensitivity=.5f+value/100f
                    prefs.edit().putFloat("sensitivity",tracker.sensitivity).apply()
                }
                override fun onStartTrackingTouch(bar: SeekBar?) {}
                override fun onStopTrackingTouch(bar: SeekBar?) {}
            })
        })
        row(Switch(this).apply {
            text="Impact vibration"; setTextColor(Color.WHITE); isChecked=vibrationEnabled
            setOnCheckedChangeListener { _, checked ->
                vibrationEnabled=checked; prefs.edit().putBoolean("vibration",checked).apply()
            }
        })
        row(button("Test vibration") {
            if (!vibrationEnabled) Toast.makeText(this,"Turn on impact vibration first",Toast.LENGTH_SHORT).show()
            else vibrateImpact("power")
        })
        setContentView(scroll)
    }

    private fun connect(url: String) {
        prefs.edit().putString("address",url).apply()
        address.setText(url); seen.clear(); bluetooth.disconnect(); link.connect(url)
    }

    private fun openScanner() {
        if (checkSelfPermission(android.Manifest.permission.CAMERA) != PackageManager.PERMISSION_GRANTED) {
            requestPermissions(arrayOf(android.Manifest.permission.CAMERA), 703)
            return
        }
        startActivityForResult(Intent(this,ControllerCaptureActivity::class.java),704)
    }

    @Deprecated("Android activity result callback used by QR scanner")
    override fun onActivityResult(requestCode: Int, resultCode: Int, data: Intent?) {
        if (requestCode==702) { if (resultCode==RESULT_OK) picker.show(); return }
        if (requestCode==704) {
            if (resultCode==RESULT_OK) data?.getStringExtra("address")?.let { connect(it) }
            return
        }
        super.onActivityResult(requestCode,resultCode,data)
    }

    override fun onRequestPermissionsResult(requestCode: Int, permissions: Array<String>, grantResults: IntArray) {
        super.onRequestPermissionsResult(requestCode,permissions,grantResults)
        if (requestCode==703) {
            if (grantResults.firstOrNull()==PackageManager.PERMISSION_GRANTED) openScanner()
            else Toast.makeText(this,"Camera permission is needed to scan. You can also enter the PC address.",Toast.LENGTH_LONG).show()
            return
        }
        if (requestCode==701 && grantResults.isNotEmpty() && grantResults.all { it==android.content.pm.PackageManager.PERMISSION_GRANTED }) picker.show()
    }

    private fun onHit(obj: JSONObject) {
        val id = obj.optString("id")
        if (id.isEmpty() || !seen.add(id)) return
        if (seen.size > 128) seen.remove(seen.first())
        if (!vibrationEnabled) return
        motionText.text="Bat contact · ${obj.optString("grade")}"
        vibrateImpact(obj.optString("grade"))
    }

    @Suppress("DEPRECATION")
    private fun vibrateImpact(grade: String) {
        val vibrator = if (Build.VERSION.SDK_INT >= 31)
            (getSystemService(Context.VIBRATOR_MANAGER_SERVICE) as VibratorManager).defaultVibrator
        else @Suppress("DEPRECATION") (getSystemService(Context.VIBRATOR_SERVICE) as Vibrator)
        if (!vibrator.hasVibrator()) return
        val effect = when (grade) {
            "edge" -> VibrationEffect.createOneShot(18,75)
            "perfect" -> VibrationEffect.createWaveform(longArrayOf(0,35,22,55), intArrayOf(0,230,0,255),-1)
            "power" -> VibrationEffect.createOneShot(65,255)
            else -> VibrationEffect.createOneShot(38,155)
        }
        try { vibrator.vibrate(effect) }
        catch (_: Exception) { Toast.makeText(this,"Vibration is unavailable on this device",Toast.LENGTH_SHORT).show() }
    }

    override fun onResume() {
        super.onResume()
        for (type in intArrayOf(Sensor.TYPE_ACCELEROMETER,Sensor.TYPE_GYROSCOPE,Sensor.TYPE_ROTATION_VECTOR)) {
            sensors.getDefaultSensor(type)?.let { sensors.registerListener(this,it,SensorManager.SENSOR_DELAY_GAME) }
        }
        if (sensors.getDefaultSensor(Sensor.TYPE_GYROSCOPE)==null)
            statusText.text="Gyroscope unavailable · accelerometer mode"
        handler.post(tick)
    }
    override fun onPause() { handler.removeCallbacks(tick); sensors.unregisterListener(this); super.onPause() }
    override fun onDestroy() { picker.cleanup(); bluetooth.close(); link.close(); super.onDestroy() }
    override fun onSensorChanged(event: SensorEvent) { tracker.accept(event) }
    override fun onAccuracyChanged(sensor: Sensor?, accuracy: Int) {}
}


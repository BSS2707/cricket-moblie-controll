package com.realcricket.controller

import android.annotation.SuppressLint
import android.bluetooth.BluetoothDevice
import android.bluetooth.BluetoothSocket
import android.os.Handler
import android.os.Looper
import org.json.JSONObject
import java.util.UUID
import java.util.concurrent.Executors

@SuppressLint("MissingPermission")
class BluetoothLink(private val status: (String)->Unit, private val hit: (JSONObject)->Unit) {
    private val main = Handler(Looper.getMainLooper())
    private val writes = Executors.newSingleThreadExecutor()
    @Volatile private var generation = 0
    @Volatile private var socket: BluetoothSocket? = null
    @Volatile private var connected = false
    private var device: BluetoothDevice? = null
    private val retry = Runnable { device?.let { open(it) } }
    private val spp = UUID.fromString("00001101-0000-1000-8000-00805F9B34FB")

    fun connect(target: BluetoothDevice) {
        disconnect()
        device=target
        open(target)
    }
    private fun open(target: BluetoothDevice) {
        val g=++generation
        status("Bluetooth connecting…")
        Thread {
            try {
                val s=target.createRfcommSocketToServiceRecord(spp)
                socket=s
                s.connect()
                if (g!=generation) { s.close(); return@Thread }
                connected=true
                main.post { if (g==generation) status("Bluetooth connected") }
                val reader=s.inputStream.bufferedReader()
                while (g==generation) {
                    val line=reader.readLine() ?: break
                    val obj=try { JSONObject(line) } catch (_: Exception) { continue }
                    main.post {
                        if (g==generation) when(obj.optString("type")) {
                            "BAT_HIT" -> hit(obj)
                            "PONG" -> status("Bluetooth connected · ${System.currentTimeMillis()-obj.optLong("time")} ms")
                        }
                    }
                }
                s.close()
            } catch (_: Exception) { try { socket?.close() } catch (_: Exception) {} }
            main.post {
                if (g==generation && device!=null) {
                    connected=false
                    status("Bluetooth disconnected · retrying")
                    main.removeCallbacks(retry); main.postDelayed(retry,2000)
                }
            }
        }.start()
    }
    fun send(obj: JSONObject) {
        if (!connected) return
        val s=socket ?: return
        val bytes=(obj.toString()+"\n").toByteArray(Charsets.UTF_8)
        writes.execute { try { s.outputStream.write(bytes) } catch (_: Exception) {} }
    }
    fun disconnect() {
        generation++
        connected=false
        device=null
        main.removeCallbacks(retry)
        try { socket?.close() } catch (_: Exception) {}
        socket=null
    }
    fun close() { disconnect(); writes.shutdown() }
}

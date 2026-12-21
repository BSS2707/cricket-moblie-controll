package com.realcricket.controller

import android.os.Handler
import android.os.Looper
import okhttp3.*
import org.json.JSONObject
import java.util.concurrent.TimeUnit

class ControllerLink(private val status: (String) -> Unit, private val hit: (JSONObject) -> Unit) {
    private val main = Handler(Looper.getMainLooper())
    private val client = OkHttpClient.Builder().pingInterval(15, TimeUnit.SECONDS)
        .connectTimeout(5, TimeUnit.SECONDS).build()
    private var socket: WebSocket? = null
    private var address: String? = null
    private var generation = 0
    private var connected = false
    private val retry = Runnable { open() }

    fun connect(url: String) {
        if (!url.startsWith("ws://")) { status("Enter a ws:// address"); return }
        try { Request.Builder().url(url).build() } catch (_: IllegalArgumentException) {
            status("Invalid address"); return
        }
        disconnect()
        address = url
        open()
    }

    private fun open() {
        val url = address ?: return
        val current = ++generation
        status("Connecting…")
        socket = client.newWebSocket(Request.Builder().url(url).build(), object : WebSocketListener() {
            override fun onOpen(ws: WebSocket, response: Response) {
                main.post {
                    if (current == generation) { connected = true; status("Connected") }
                }
            }
            override fun onMessage(ws: WebSocket, text: String) {
                main.post {
                    if (current != generation) return@post
                    try {
                        val obj = JSONObject(text)
                        when (obj.optString("type")) {
                            "BAT_HIT" -> hit(obj)
                            "PONG" -> status("Connected · ${System.currentTimeMillis()-obj.optLong("time")} ms")
                        }
                    } catch (_: Exception) { status("Invalid message received") }
                }
            }
            override fun onFailure(ws: WebSocket, t: Throwable, response: Response?) = lost(current)
            override fun onClosed(ws: WebSocket, code: Int, reason: String) = lost(current)
        })
    }

    private fun lost(current: Int) {
        main.post {
            if (current == generation && address != null) {
                connected = false
                status("Disconnected · retrying")
                main.removeCallbacks(retry)
                main.postDelayed(retry, 2000)
            }
        }
    }

    fun send(obj: JSONObject) { if (connected) socket?.send(obj.toString()) }
    fun disconnect() {
        generation++
        address = null
        connected = false
        main.removeCallbacks(retry)
        socket?.close(1000, "Disconnected")
        socket = null
        status("Disconnected")
    }
    fun close() { disconnect(); client.dispatcher.executorService.shutdown() }
}

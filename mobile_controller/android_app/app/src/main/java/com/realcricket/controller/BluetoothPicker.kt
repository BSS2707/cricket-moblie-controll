package com.realcricket.controller

import android.Manifest
import android.annotation.SuppressLint
import android.app.Activity
import android.app.AlertDialog
import android.bluetooth.*
import android.content.*
import android.content.pm.PackageManager
import android.os.Build
import android.widget.ArrayAdapter
import android.widget.Toast

@SuppressLint("MissingPermission")
class BluetoothPicker(private val activity: Activity, private val selected: (BluetoothDevice)->Unit) {
    private val devices=LinkedHashMap<String,BluetoothDevice>()
    private var adapter: BluetoothAdapter?=null
    private var registered=false
    private var list: ArrayAdapter<String>?=null
    private val receiver=object: BroadcastReceiver() {
        override fun onReceive(context: Context?, intent: Intent?) {
            if (intent?.action==BluetoothDevice.ACTION_FOUND) {
                @Suppress("DEPRECATION")
                val device=intent.getParcelableExtra<BluetoothDevice>(BluetoothDevice.EXTRA_DEVICE)
                if (device!=null) add(device)
            }
        }
    }
    private fun add(device: BluetoothDevice) {
        if (devices.putIfAbsent(device.address,device)==null)
            list?.add("${device.name ?: "Device"}  ·  ${device.address}")
    }
    fun show() {
        val needed=if (Build.VERSION.SDK_INT>=31)
            arrayOf(Manifest.permission.BLUETOOTH_SCAN,Manifest.permission.BLUETOOTH_CONNECT)
        else arrayOf(Manifest.permission.ACCESS_FINE_LOCATION)
        if (needed.any { activity.checkSelfPermission(it)!=PackageManager.PERMISSION_GRANTED }) {
            activity.requestPermissions(needed,701); return
        }
        adapter=(activity.getSystemService(Context.BLUETOOTH_SERVICE) as? BluetoothManager)?.adapter
        val a=adapter ?: run { toast("Bluetooth unavailable"); return }
        if (!a.isEnabled) {
            activity.startActivityForResult(Intent(BluetoothAdapter.ACTION_REQUEST_ENABLE),702); return
        }
        cleanup()
        devices.clear()
        list=ArrayAdapter(activity,android.R.layout.simple_list_item_1,mutableListOf())
        for (device in a.bondedDevices) add(device)
        if (Build.VERSION.SDK_INT>=33)
            activity.registerReceiver(receiver,IntentFilter(BluetoothDevice.ACTION_FOUND),Context.RECEIVER_EXPORTED)
        else activity.registerReceiver(receiver,IntentFilter(BluetoothDevice.ACTION_FOUND))
        registered=true
        val dialog=AlertDialog.Builder(activity).setTitle("Bluetooth devices")
            .setAdapter(list) { _, index ->
                val device=devices.values.elementAtOrNull(index)
                cleanup()
                if (device!=null) selected(device)
            }.setNegativeButton("Cancel") { _,_ -> cleanup() }.create()
        dialog.setOnDismissListener { cleanup() }
        dialog.show()
        a.startDiscovery()
    }
    private fun toast(message: String) { Toast.makeText(activity,message,Toast.LENGTH_SHORT).show() }
    fun cleanup() {
        if (registered) {
            activity.unregisterReceiver(receiver); registered=false
            try { adapter?.cancelDiscovery() } catch (_: SecurityException) {}
        }
    }
}

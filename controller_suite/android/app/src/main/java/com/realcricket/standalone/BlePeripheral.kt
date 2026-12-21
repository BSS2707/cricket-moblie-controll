package com.realcricket.standalone

import android.annotation.SuppressLint
import android.bluetooth.BluetoothDevice
import android.bluetooth.BluetoothGatt
import android.bluetooth.BluetoothGattCharacteristic
import android.bluetooth.BluetoothGattDescriptor
import android.bluetooth.BluetoothGattServer
import android.bluetooth.BluetoothGattServerCallback
import android.bluetooth.BluetoothGattService
import android.bluetooth.BluetoothManager
import android.bluetooth.le.AdvertiseCallback
import android.bluetooth.le.AdvertiseData
import android.bluetooth.le.AdvertiseSettings
import android.bluetooth.le.BluetoothLeAdvertiser
import android.content.Context
import android.os.Build
import android.os.ParcelUuid
import java.nio.ByteBuffer
import java.nio.ByteOrder
import java.util.UUID

@SuppressLint("MissingPermission")
class BlePeripheral(
    private val context: Context,
    private val status: (String, String) -> Unit,
    private val onHit: (Int, Int) -> Unit
) {
    private val manager = context.getSystemService(Context.BLUETOOTH_SERVICE) as BluetoothManager
    private var server: BluetoothGattServer? = null
    private var advertiser: BluetoothLeAdvertiser? = null
    private var connectedDevice: BluetoothDevice? = null
    @Volatile private var notificationsEnabled = false
    private var sequence = 0

    private val swingCharacteristic = BluetoothGattCharacteristic(
        SWING_UUID,
        BluetoothGattCharacteristic.PROPERTY_NOTIFY,
        BluetoothGattCharacteristic.PERMISSION_READ
    ).apply {
        addDescriptor(BluetoothGattDescriptor(CCCD_UUID, BluetoothGattDescriptor.PERMISSION_READ or BluetoothGattDescriptor.PERMISSION_WRITE))
    }

    private val hitCharacteristic = BluetoothGattCharacteristic(
        HIT_UUID,
        BluetoothGattCharacteristic.PROPERTY_WRITE or BluetoothGattCharacteristic.PROPERTY_WRITE_NO_RESPONSE,
        BluetoothGattCharacteristic.PERMISSION_WRITE
    )

    private val callback = object : BluetoothGattServerCallback() {
        override fun onServiceAdded(statusCode: Int, service: BluetoothGattService) {
            if (service.uuid != SERVICE_UUID) return
            if (statusCode != BluetoothGatt.GATT_SUCCESS) {
                status("status", "Could not register the controller GATT service (code $statusCode)")
                stopAdvertising()
                return
            }
            startBluetoothAdvertising()
        }

        override fun onConnectionStateChange(device: BluetoothDevice, statusCode: Int, newState: Int) {
            if (newState == BluetoothGatt.STATE_CONNECTED) {
                connectedDevice = device
                status("connection", "Connected to ${device.name ?: "desktop controller"}")
            } else if (newState == BluetoothGatt.STATE_DISCONNECTED) {
                connectedDevice = null
                notificationsEnabled = false
                status("connection", "Desktop disconnected · advertising for reconnect")
            }
        }

        override fun onDescriptorWriteRequest(
            device: BluetoothDevice,
            requestId: Int,
            descriptor: BluetoothGattDescriptor,
            preparedWrite: Boolean,
            responseNeeded: Boolean,
            offset: Int,
            value: ByteArray
        ) {
            if (descriptor.uuid == CCCD_UUID && offset == 0) {
                notificationsEnabled = value.contentEquals(BluetoothGattDescriptor.ENABLE_NOTIFICATION_VALUE)
            }
            if (responseNeeded) server?.sendResponse(device, requestId, BluetoothGatt.GATT_SUCCESS, 0, null)
        }

        override fun onCharacteristicWriteRequest(
            device: BluetoothDevice,
            requestId: Int,
            characteristic: BluetoothGattCharacteristic,
            preparedWrite: Boolean,
            responseNeeded: Boolean,
            offset: Int,
            value: ByteArray
        ) {
            val valid = characteristic.uuid == HIT_UUID && value.size >= 3 && (value[0].toInt() and 0xff) == HIT_OPCODE
            if (valid) onHit(value[2].toInt() and 0xff, value[1].toInt() and 0xff)
            if (responseNeeded) {
                server?.sendResponse(device, requestId, if (valid) BluetoothGatt.GATT_SUCCESS else BluetoothGatt.GATT_FAILURE, 0, null)
            }
        }
    }

    fun startAdvertising() {
        try {
            val adapter = manager.adapter
            if (adapter == null || !adapter.isEnabled) {
                status("status", "Bluetooth is unavailable or switched off")
                return
            }
            val bleAdvertiser = adapter.bluetoothLeAdvertiser
            if (bleAdvertiser == null) {
                status("status", "This phone cannot advertise Bluetooth LE services")
                return
            }
            stopAdvertising()
            server = manager.openGattServer(context, callback)
            advertiser = bleAdvertiser
            val service = BluetoothGattService(SERVICE_UUID, BluetoothGattService.SERVICE_TYPE_PRIMARY).apply {
                addCharacteristic(swingCharacteristic)
                addCharacteristic(hitCharacteristic)
            }
            if (server?.addService(service) != true) {
                stopAdvertising()
                status("status", "Could not register the controller GATT service")
                return
            }
            status("status", "Registering the controller GATT service")
        } catch (error: SecurityException) {
            stopAdvertising()
            status("status", "Bluetooth permission denied: ${error.message ?: "permission required"}")
        } catch (error: Exception) {
            stopAdvertising()
            status("status", "Bluetooth setup failed: ${error.message ?: "unknown error"}")
        }
    }

    private fun startBluetoothAdvertising() {
        val bleAdvertiser = advertiser ?: return
        try {
            val settings = AdvertiseSettings.Builder()
                .setAdvertiseMode(AdvertiseSettings.ADVERTISE_MODE_LOW_LATENCY)
                .setConnectable(true)
                .setTimeout(0)
                .setTxPowerLevel(AdvertiseSettings.ADVERTISE_TX_POWER_MEDIUM)
                .build()
            val payload = AdvertiseData.Builder()
                .addServiceUuid(ParcelUuid(SERVICE_UUID))
                .setIncludeDeviceName(false)
                .build()
            val scanResponse = AdvertiseData.Builder().setIncludeDeviceName(true).build()
            bleAdvertiser.startAdvertising(settings, payload, scanResponse, advertiseCallback)
            status("status", "Advertising as RC3D Bat Controller")
        } catch (error: SecurityException) {
            status("status", "Bluetooth permission denied: ${error.message ?: "permission required"}")
        } catch (error: Exception) {
            status("status", "Bluetooth setup failed: ${error.message ?: "unknown error"}")
        }
    }

    private val advertiseCallback = object : AdvertiseCallback() {
        override fun onStartSuccess(settingsInEffect: AdvertiseSettings) {
            status("advertising", "Waiting for desktop to discover this phone")
        }
        override fun onStartFailure(errorCode: Int) {
            status("status", "BLE advertising failed (code $errorCode)")
        }
    }

    fun stopAdvertising() {
        try { advertiser?.stopAdvertising(advertiseCallback) } catch (_: Exception) { }
        try { server?.close() } catch (_: Exception) { }
        advertiser = null
        server = null
        connectedDevice = null
        notificationsEnabled = false
        status("connection", "Disconnected")
    }

    fun sendSwing(rotationDegreesPerSecond: Float, direction: Float, power: Int, flags: Int) {
        val speed = (rotationDegreesPerSecond * 10f).toInt().coerceIn(0, 65535)
        val heading = (direction * 100f).toInt().coerceIn(-18000, 18000)
        val packet = ByteBuffer.allocate(8).order(ByteOrder.LITTLE_ENDIAN)
            .put(SWING_OPCODE.toByte()).put((++sequence and 0xff).toByte())
            .putShort(speed.toShort()).putShort(heading.toShort())
            .put(power.coerceIn(0, 100).toByte()).put(flags.toByte()).array()
        notifySwing(packet)
    }

    fun sendTelemetry(acceleration: Float, rotationDegreesPerSecond: Float, direction: Float) {
        val acceleration = (acceleration * 100f).toInt().coerceIn(0, 65535)
        val rotation = (rotationDegreesPerSecond * 10f).toInt().coerceIn(0, 65535)
        val heading = (direction.toInt() + 180).coerceIn(0, 255)
        val packet = ByteBuffer.allocate(8).order(ByteOrder.LITTLE_ENDIAN)
            .put(TELEMETRY_OPCODE.toByte()).put((++sequence and 0xff).toByte())
            .putShort(acceleration.toShort()).putShort(rotation.toShort())
            .put(heading.toByte()).put(0).array()
        notifySwing(packet)
    }

    private fun notifySwing(packet: ByteArray) {
        val device = connectedDevice ?: return
        if (!notificationsEnabled) return
        try {
            if (Build.VERSION.SDK_INT >= 33) {
                server?.notifyCharacteristicChanged(device, swingCharacteristic, false, packet)
            } else {
                swingCharacteristic.value = packet
                @Suppress("DEPRECATION")
                server?.notifyCharacteristicChanged(device, swingCharacteristic, false)
            }
        } catch (error: Exception) {
            status("diagnostic", "BLE notify failed: ${error.message ?: "unknown error"}")
        }
    }

    fun close() = stopAdvertising()

    companion object {
        val SERVICE_UUID: UUID = UUID.fromString("7a3c0001-9e76-4f2c-9b43-0d5f1c0c3a10")
        private val SWING_UUID: UUID = UUID.fromString("7a3c0002-9e76-4f2c-9b43-0d5f1c0c3a10")
        private val HIT_UUID: UUID = UUID.fromString("7a3c0003-9e76-4f2c-9b43-0d5f1c0c3a10")
        private val CCCD_UUID: UUID = UUID.fromString("00002902-0000-1000-8000-00805f9b34fb")
        private const val SWING_OPCODE = 1
        private const val HIT_OPCODE = 2
        private const val TELEMETRY_OPCODE = 3
    }
}
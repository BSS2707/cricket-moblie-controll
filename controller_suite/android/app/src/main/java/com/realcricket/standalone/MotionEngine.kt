package com.realcricket.standalone

import android.hardware.Sensor
import android.hardware.SensorEvent
import kotlin.math.abs
import kotlin.math.max
import kotlin.math.sqrt

data class MotionSnapshot(
    val acceleration: Float,
    val rotation: Float,
    val direction: Float,
    val power: Int,
    val active: Boolean,
    val swingSequence: Int,
    val shotFlags: Int
)

class MotionEngine {
    private val gravity = FloatArray(3)
    private val gyro = FloatArray(3)
    private val neutralGyro = FloatArray(3)
    private var linearAcceleration = 0f
    private var peakPower = 0
    private var activeUntil = 0L
    private var lastSwing = 0L
    private var sequence = 0
    private var armed = true
    private var direction = 0f
    private var flags = 0
    @Volatile private var sensitivity = 1f
    @Volatile private var calibrating = false

    fun setSensitivity(value: Float) { sensitivity = value.coerceIn(0.5f, 2f) }
    fun calibrate() { calibrating = true }

    @Synchronized fun accept(event: SensorEvent) {
        when (event.sensor.type) {
            Sensor.TYPE_ACCELEROMETER -> {
                var sum = 0f
                for (axis in 0..2) {
                    gravity[axis] = 0.92f * gravity[axis] + 0.08f * event.values[axis]
                    val delta = event.values[axis] - gravity[axis]
                    sum += delta * delta
                }
                linearAcceleration = sqrt(sum)
            }
            Sensor.TYPE_GYROSCOPE -> {
                for (axis in 0..2) gyro[axis] = event.values[axis]
                if (calibrating) {
                    gyro.copyInto(neutralGyro)
                    calibrating = false
                }
            }
        }
    }

    @Synchronized fun snapshot(now: Long): MotionSnapshot {
        val x = gyro[0] - neutralGyro[0]
        val y = gyro[1] - neutralGyro[1]
        val z = gyro[2] - neutralGyro[2]
        val angularRad = sqrt(x * x + y * y + z * z)
        val rotation = angularRad * 57.29578f
        val strength = max(angularRad / 5f, linearAcceleration / 14f)
        val threshold = 0.30f / sensitivity
        if (strength < threshold * 0.62f) armed = true
        if (armed && strength >= threshold && now - lastSwing > 320L) {
            armed = false
            lastSwing = now
            activeUntil = now + 380L
            sequence = (sequence + 1) and 0xff
            peakPower = 0
        }
        if (now < activeUntil) {
            val power = (((strength - threshold) / 1.8f) * 100f).toInt().coerceIn(0, 100)
            peakPower = max(peakPower, power)
            direction = ((y + z * 0.35f) / max(0.05f, angularRad) * 90f).coerceIn(-180f, 180f)
            flags = when {
                abs(x) > abs(y) * 1.3f -> 2
                abs(direction) > 35f -> 1
                else -> 0
            }
        }
        return MotionSnapshot(
            acceleration = linearAcceleration,
            rotation = rotation,
            direction = direction,
            power = peakPower,
            active = now < activeUntil,
            swingSequence = sequence,
            shotFlags = flags
        )
    }
}
package com.realcricket.controller

import android.hardware.Sensor
import android.hardware.SensorEvent
import android.hardware.SensorManager
import kotlin.math.abs
import kotlin.math.max
import kotlin.math.sqrt

data class Motion(val speed: Float, val direction: Float, val loft: Float, val shot: String,
                  val active: Boolean, val swing: Long)

/** Uses angular velocity for swing speed and a calibrated orientation for direction. */
class MotionTracker {
    private val gravity = FloatArray(3)
    private val gyro = FloatArray(3)
    private val orientation = FloatArray(3)
    private val neutral = FloatArray(3)
    private var linear = 0f
    private var initialized = false
    private var calibrateNext = true
    private var activeUntil = 0L
    private var lastTrigger = 0L
    private var armed = true
    private var swingId = 0L
    private var peak = 0f
    private var direction = 0f
    private var loft = .08f
    private var shot = "Defensive Shot"
    var sensitivity = 1f

    fun calibrate() { calibrateNext = true }

    fun accept(e: SensorEvent) {
        when (e.sensor.type) {
            Sensor.TYPE_ACCELEROMETER -> {
                if (!initialized) {
                    for (i in 0..2) gravity[i] = e.values[i]
                    initialized = true
                }
                var sum = 0f
                for (i in 0..2) {
                    gravity[i] = .90f * gravity[i] + .10f * e.values[i]
                    val d = e.values[i] - gravity[i]
                    sum += d*d
                }
                linear = sqrt(sum)
            }
            Sensor.TYPE_GYROSCOPE -> for (i in 0..2) gyro[i] = e.values[i]
            Sensor.TYPE_ROTATION_VECTOR -> {
                val matrix = FloatArray(9)
                SensorManager.getRotationMatrixFromVector(matrix, e.values)
                SensorManager.getOrientation(matrix, orientation)
                if (calibrateNext) {
                    for (i in 0..2) neutral[i] = orientation[i]
                    calibrateNext = false
                }
            }
        }
    }

    fun sample(now: Long): Motion {
        val angular = sqrt(gyro.sumOf { (it*it).toDouble() }.toFloat())
        val strength = max(angular / 5f, linear / 14f)
        val threshold = .28f / sensitivity.coerceIn(.5f,2f)
        if (strength < threshold*.65f) armed = true
        if (armed && strength > threshold && now-lastTrigger > 300) {
            armed = false
            lastTrigger = now
            activeUntil = now + 360
            swingId++
            peak = 0f
        }
        if (now < activeUntil && strength > peak) {
            peak = strength
            val yaw = gyro[1] + .6f * (orientation[0]-neutral[0])
            val up = gyro[0]
            direction = (yaw / max(1f,angular)).coerceIn(-1f,1f)
            loft = if (up > 1.5f && abs(up) > abs(gyro[2])) .48f else .10f
            shot = when {
                strength < .65f -> "Defensive Shot"
                loft > .3f -> "Lofted Shot"
                abs(gyro[2]) > abs(yaw)*1.4f && strength > 1.1f -> "Pull Shot"
                abs(gyro[2]) > abs(yaw)*1.4f -> "Cut Shot"
                abs(direction) > .35f -> "Cover Drive"
                else -> "Straight Drive"
            }
        }
        return Motion((peak*sensitivity).coerceIn(0f,2f), direction, loft, shot,
            now < activeUntil, swingId)
    }
}

package com.realcricket.controller

import android.app.Activity
import android.content.Intent
import android.graphics.Color
import android.os.Bundle
import android.view.View
import android.widget.Button
import android.widget.LinearLayout
import android.widget.TextView
import com.google.zxing.BarcodeFormat
import com.journeyapps.barcodescanner.BarcodeCallback
import com.journeyapps.barcodescanner.BarcodeResult
import com.journeyapps.barcodescanner.CameraPreview
import com.journeyapps.barcodescanner.DecoratedBarcodeView
import com.journeyapps.barcodescanner.DefaultDecoderFactory

class ControllerCaptureActivity : Activity() {
    private lateinit var scanner: DecoratedBarcodeView
    private lateinit var status: TextView
    private lateinit var retry: Button
    private var failed = false

    private fun dp(value: Int) = (value * resources.displayMetrics.density + .5f).toInt()

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val layout = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setBackgroundColor(Color.rgb(16,29,48))
        }
        scanner = DecoratedBarcodeView(this).apply {
            setDecoderFactory(DefaultDecoderFactory(listOf(BarcodeFormat.QR_CODE)))
        }
        layout.addView(scanner, LinearLayout.LayoutParams(-1,0,1f))
        status = TextView(this).apply {
            text = "Point the camera at the PC QR code"
            setTextColor(Color.WHITE)
            setPadding(dp(18),dp(12),dp(18),dp(12))
            textSize = 17f
        }
        layout.addView(status)
        retry = Button(this).apply {
            text = "Retry camera"
            visibility = View.GONE
            setOnClickListener {
                failed = false
                visibility = View.GONE
                status.text = "Point the camera at the PC QR code"
                scanner.resume()
            }
        }
        layout.addView(retry)
        layout.addView(Button(this).apply {
            text = "Back to controller"
            setOnClickListener { finish() }
        })
        setContentView(layout)
        scanner.barcodeView.addStateListener(object : CameraPreview.StateListener {
            override fun previewSized() {}
            override fun previewStarted() {}
            override fun previewStopped() {}
            override fun cameraClosed() {}
            override fun cameraError(error: Exception) {
                failed = true
                status.text = "Camera could not start. Close other camera apps and retry, or go back to enter the PC address."
                retry.visibility = View.VISIBLE
            }
        })
        scanner.decodeSingle(object : BarcodeCallback {
            override fun barcodeResult(result: BarcodeResult) {
                val address = result.text
                if (address.startsWith("ws://")) {
                    setResult(RESULT_OK, Intent().putExtra("address",address))
                    finish()
                } else {
                    status.text = "This is not a Real Cricket PC address. Try the PC QR code again."
                    scanner.decodeSingle(this)
                }
            }
        })
    }

    override fun onResume() {
        super.onResume()
        if (!failed) scanner.resume()
    }

    override fun onPause() {
        scanner.pause()
        super.onPause()
    }
}

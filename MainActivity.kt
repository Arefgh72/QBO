package com.example.qboweb

import android.annotation.SuppressLint
import android.content.Context
import android.os.Bundle
import android.webkit.WebSettings
import android.webkit.WebView
import android.webkit.WebViewClient
import android.widget.Toast
import androidx.activity.OnBackPressedCallback
import androidx.appcompat.app.AppCompatActivity
import com.google.android.material.floatingactionbutton.FloatingActionButton
import com.google.mlkit.vision.barcode.common.Barcode
import com.google.mlkit.vision.codescanner.GmsBarcodeScannerOptions
import com.google.mlkit.vision.codescanner.GmsBarcodeScanning

class MainActivity : AppCompatActivity() {

    private lateinit var webView: WebView
    private var isViewingTempPage = false
    private val PREFS_NAME = "QBOPrefs"
    private val KEY_HOME_HTML = "saved_qbo_0_html"

    // صفحه پیش فرض اولیه با کد داخلی QBO-0
    private val defaultHomeHtml = """
        <!DOCTYPE html>
        <html lang="fa" dir="rtl">
        <head>
            <meta charset="UTF-8">
            <meta name="qbo-id" content="QBO-0">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <style>
                body { font-family: sans-serif; background: #0f172a; color: #f8fafc; display: flex; flex-direction: column; align-items: center; justify-content: center; height: 100vh; margin: 0; text-align: center; padding: 20px; box-sizing: border-box; }
                .card { background: #1e293b; padding: 28px; border-radius: 16px; box-shadow: 0 10px 25px rgba(0,0,0,0.4); max-width: 400px; }
                h1 { color: #38bdf8; margin-top: 0; font-size: 22px; }
                p { line-height: 1.6; color: #cbd5e1; font-size: 14px; }
                .badge { background: #0284c7; padding: 4px 12px; border-radius: 99px; font-size: 12px; display: inline-block; margin-bottom: 12px; }
            </style>
        </head>
        <body>
            <div class="card">
                <span class="badge">QBO-0 | صفحه اصلی دائمی</span>
                <h1>خوش آمدید</h1>
                <p>این صفحه اصلی پیش فرض شماست. با زدن دکمه دوربین پایین صفحه، یک کد QR حاوی HTML اسکن کنید.</p>
                <p>اگر کد دارای شناسه <b>QBO-0</b> باشد، جایگزین دائمی این صفحه می شود؛ در غیر این صورت به صورت موقت نمایش داده خواهد شد.</p>
            </div>
        </body>
        </html>
    """.trimIndent()

    @SuppressLint("SetJavaScriptEnabled")
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContentView(R.layout.activity_main)

        webView = findViewById(R.id.webView)
        val btnScan: FloatingActionButton = findViewById(R.id.btnScan)

        setupWebView()
        loadPermanentHome()

        btnScan.setOnClickListener {
            startQrScanner()
        }

        // مدیریت دکمه بازگشت گوشی: اگر در صفحه موقت بودیم، برگرد به صفحه اصلی QBO-0
        onBackPressedDispatcher.addCallback(this, object : OnBackPressedCallback(true) {
            override fun handleOnBackPressed() {
                if (webView.canGoBack()) {
                    webView.goBack()
                } else if (isViewingTempPage) {
                    loadPermanentHome()
                    Toast.makeText(this@MainActivity, "بازگشت به صفحه اصلی (QBO-0)", Toast.LENGTH_SHORT).show()
                } else {
                    isEnabled = false
                    onBackPressedDispatcher.onBackPressed()
                }
            }
        })
    }

    @SuppressLint("SetJavaScriptEnabled")
    private fun setupWebView() {
        webView.webViewClient = WebViewClient()
        webView.settings.apply {
            javaScriptEnabled = true // اجرای کامل اسکریپت های مدرن داخل HTML
            domStorageEnabled = true // اجازه ذخیره سازی لوکال استوریج در وب ویو
            allowFileAccess = false
            cacheMode = WebSettings.LOAD_NO_CACHE
        }
    }

    private fun loadPermanentHome() {
        val prefs = getSharedPreferences(PREFS_NAME, Context.MODE_PRIVATE)
        val savedHtml = prefs.getString(KEY_HOME_HTML, defaultHomeHtml) ?: defaultHomeHtml
        isViewingTempPage = false
        renderHtmlInWebView(savedHtml)
    }

    private fun saveNewPermanentHome(htmlContent: String) {
        val prefs = getSharedPreferences(PREFS_NAME, Context.MODE_PRIVATE)
        prefs.edit().putString(KEY_HOME_HTML, htmlContent).apply()
    }

    private fun renderHtmlInWebView(htmlContent: String) {
        // استفاده از loadDataWithBaseURL برای پشتیبانی کامل از UTF-8 (فارسی) و تگ های مدرن
        webView.loadDataWithBaseURL(
            "https://qbo.local/",
            htmlContent,
            "text/html",
            "UTF-8",
            null
        )
    }

    private fun startQrScanner() {
        val options = GmsBarcodeScannerOptions.Builder()
            .setBarcodeFormats(Barcode.FORMAT_QR_CODE)
            .enableAutoZoom() // زوم خودکار برای اسکن راحت تر کدهای شلوغ حاوی HTML
            .build()

        val scanner = GmsBarcodeScanning.getClient(this, options)

        scanner.startScan()
            .addOnSuccessListener { barcode ->
                val rawValue = barcode.rawValue
                if (!rawValue.isNullOrBlank()) {
                    processScannedContent(rawValue)
                }
            }
            .addOnFailureListener { e ->
                Toast.makeText(this, "خطا در اسکن: ${e.localizedMessage}", Toast.LENGTH_SHORT).show()
            }
    }

    private fun processScannedContent(content: String) {
        val trimmed = content.trim()

        // بررسی معتبر بودن ساختار HTML
        val isValidHtml = trimmed.contains("<html", ignoreCase = true) ||
                          trimmed.contains("<!doctype html", ignoreCase = true) ||
                          (trimmed.startsWith("<") && trimmed.endsWith(">"))

        if (!isValidHtml) {
            Toast.makeText(this, "این QR حاوی کد HTML معتبر نیست!", Toast.LENGTH_LONG).show()
            return
        }

        // بررسی وجود کد کلیدی QBO-0 در هر جای HTML (تگ متا، کامنت یا متن)
        if (trimmed.contains("QBO-0")) {
            saveNewPermanentHome(trimmed)
            isViewingTempPage = false
            renderHtmlInWebView(trimmed)
            Toast.makeText(this, "صفحه اصلی (QBO-0) با موفقیت بروزرسانی و ذخیره شد!", Toast.LENGTH_LONG).show()
        } else {
            // نمایش به صورت سایت لوکال موقت
            isViewingTempPage = true
            renderHtmlInWebView(trimmed)
            Toast.makeText(this, "نمایش موقت لوکال (با دکمه Back به صفحه اصلی برمی گردید)", Toast.LENGTH_SHORT).show()
        }
    }
}

import os

files = {
    "settings.gradle.kts": """pluginManagement {
    repositories {
        google()
        mavenCentral()
        gradlePluginPortal()
    }
}
dependencyResolutionManagement {
    repositoriesMode.set(RepositoriesMode.FAIL_ON_PROJECT_REPOS)
    repositories {
        google()
        mavenCentral()
    }
}
rootProject.name = "QBOWeb"
include(":app")
""",

    "build.gradle.kts": """plugins {
    id("com.android.application") version "8.3.0" apply false
    id("org.jetbrains.kotlin.android") version "1.9.22" apply false
}
""",

    "gradle.properties": """org.gradle.jvmargs=-Xmx2048m -Dfile.encoding=UTF-8
android.useAndroidX=true
kotlin.code.style=official
android.nonTransitiveRClass=true
""",

    "app/proguard-rules.pro": """-keepattributes *Annotation*
-keepclassmembers class * {
    @android.webkit.JavascriptInterface <methods>;
}
""",

    "app/build.gradle.kts": """plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
}

android {
    namespace = "com.example.qboweb"
    compileSdk = 34

    defaultConfig {
        applicationId = "com.example.qboweb"
        minSdk = 24
        targetSdk = 34
        versionCode = 1
        versionName = "1.0"
    }

    signingConfigs {
        getByName("debug") {
            // استفاده از امضای پیش فرض برای نصب بدون خطا روی تمام گوشی ها
        }
    }

    buildTypes {
        release {
            isMinifyEnabled = true
            isShrinkResources = true
            // امضای نسخه ریلیز با کلید دیباگ تا مستقیم و بدون دردسر نصب شود
            signingConfig = signingConfigs.getByName("debug")
            proguardFiles(getDefaultProguardFile("proguard-android-optimize.txt"), "proguard-rules.pro")
        }
    }

    splits {
        abi {
            isEnable = false // تضمین ساخت یک فایل APK کاملا یونیورسال
        }
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
    kotlinOptions {
        jvmTarget = "17"
    }
}

dependencies {
    implementation("androidx.core:core-ktx:1.12.0")
    implementation("androidx.appcompat:appcompat:1.6.1")
    implementation("com.google.android.material:material:1.11.0")
    implementation("com.google.android.gms:play-services-code-scanner:16.1.0")
}
""",

    "app/src/main/AndroidManifest.xml": """<?xml version="1.0" encoding="utf-8"?>
<manifest xmlns:android="http://schemas.android.com/apk/res/android">

    <!-- برای دانلود خودکار ماژول اسکنر سبک گوگل در اولین اجرا در صورت نیاز -->
    <application
        android:allowBackup="true"
        android:label="QBO Web"
        android:icon="@android:drawable/sym_def_app_icon"
        android:supportsRtl="true"
        android:usesCleartextTraffic="true"
        android:theme="@style/Theme.MaterialComponents.DayNight.NoActionBar">

        <meta-data
            android:name="com.google.mlkit.vision.DEPENDENCIES"
            android:value="barcode_ui" />

        <activity
            android:name=".MainActivity"
            android:configChanges="orientation|screenSize|keyboardHidden"
            android:exported="true">
            <intent-filter>
                <action android:name="android.intent.action.MAIN" />
                <category android:name="android.intent.category.LAUNCHER" />
            </intent-filter>
        </activity>
    </application>
</manifest>
""",

    "app/src/main/res/layout/activity_main.xml": """<?xml version="1.0" encoding="utf-8"?>
<FrameLayout xmlns:android="http://schemas.android.com/apk/res/android"
    xmlns:app="http://schemas.android.com/apk/res-auto"
    android:layout_width="match_parent"
    android:layout_height="match_parent">

    <WebView
        android:id="@+id/webView"
        android:layout_width="match_parent"
        android:layout_height="match_parent" />

    <com.google.android.material.floatingactionbutton.FloatingActionButton
        android:id="@+id/btnScan"
        android:layout_width="wrap_content"
        android:layout_height="wrap_content"
        android:layout_gravity="bottom|end"
        android:layout_margin="20dp"
        android:contentDescription="Scan QR"
        app:backgroundTint="#0284C7"
        app:tint="#FFFFFF"
        app:srcCompat="@android:drawable/ic_menu_camera" />

</FrameLayout>
""",

    "app/src/main/java/com/example/qboweb/MainActivity.kt": """package com.example.qboweb

import android.annotation.SuppressLint
import android.content.Context
import android.os.Bundle
import android.util.Base64
import android.webkit.WebChromeClient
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
import java.io.ByteArrayInputStream
import java.util.zip.GZIPInputStream

class MainActivity : AppCompatActivity() {

    private lateinit var webView: WebView
    private var isViewingTempPage = false
    private val PREFS_NAME = "QBOPrefs"
    private val KEY_HOME_HTML = "saved_qbo_0_html"

    private val defaultHomeHtml = \"\"\"
        <!DOCTYPE html>
        <html lang="fa" dir="rtl">
        <head>
            <meta charset="UTF-8">
            <meta name="qbo-id" content="QBO-0">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <style>
                body { font-family: sans-serif; background: #0f172a; color: #f8fafc; display: flex; flex-direction: column; align-items: center; justify-content: center; height: 100vh; margin: 0; text-align: center; padding: 20px; box-sizing: border-box; }
                .card { background: #1e293b; padding: 28px; border-radius: 16px; box-shadow: 0 10px 25px rgba(0,0,0,0.4); max-width: 400px; border: 1px solid #334155; }
                h1 { color: #38bdf8; margin-top: 0; font-size: 22px; }
                p { line-height: 1.7; color: #cbd5e1; font-size: 14px; }
                .badge { background: #0284c7; color: #fff; padding: 4px 12px; border-radius: 99px; font-size: 12px; display: inline-block; margin-bottom: 12px; font-weight: bold; }
            </style>
        </head>
        <body>
            <div class="card">
                <span class="badge">QBO-0 | هسته اصلی</span>
                <h1>مرورگر میکرو QBO</h1>
                <p>با زدن دکمه دوربین، هر کد QR حاوی کدهای HTML را اسکن کنید تا مستقیما به عنوان وب اپلیکیشن اجرا شود.</p>
                <p>کدهای دارای شناسه <b>QBO-0</b> جایگزین دائمی این صفحه می شوند و سایر کدها به صورت موقت اجرا خواهند شد.</p>
            </div>
        </body>
        </html>
    \"\"\".trimIndent()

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
        webView.webChromeClient = WebChromeClient()
        webView.settings.apply {
            javaScriptEnabled = true
            domStorageEnabled = true
            databaseEnabled = true
            allowFileAccess = false
            cacheMode = WebSettings.LOAD_NO_CACHE
            defaultTextEncodingName = "utf-8"
        }
    }

    private fun renderHtmlInWebView(htmlContent: String) {
        webView.clearHistory()
        webView.loadDataWithBaseURL(
            "https://qbo.local/",
            htmlContent,
            "text/html",
            "UTF-8",
            null
        )
    }

    private fun loadPermanentHome() {
        isViewingTempPage = false
        val prefs = getSharedPreferences(PREFS_NAME, Context.MODE_PRIVATE)
        val savedHtml = prefs.getString(KEY_HOME_HTML, null) ?: defaultHomeHtml
        renderHtmlInWebView(savedHtml)
    }

    private fun savePermanentHome(newHtml: String) {
        val prefs = getSharedPreferences(PREFS_NAME, Context.MODE_PRIVATE)
        prefs.edit().putString(KEY_HOME_HTML, newHtml).apply()
    }

    private fun startQrScanner() {
        val options = GmsBarcodeScannerOptions.Builder()
            .setBarcodeFormats(Barcode.FORMAT_QR_CODE)
            .enableAutoZoom()
            .build()

        val scanner = GmsBarcodeScanning.getClient(this, options)

        scanner.startScan()
            .addOnSuccessListener { barcode ->
                val rawValue = barcode.rawValue
                if (!rawValue.isNullOrBlank()) {
                    processScannedPayload(rawValue)
                }
            }
            .addOnFailureListener { e ->
                Toast.makeText(this, "خطا یا عدم آماده بودن اسکنر سیستم: ${e.localizedMessage}", Toast.LENGTH_LONG).show()
            }
    }

    private fun processScannedPayload(rawPayload: String) {
        // پشتیبانی از هر دو حالت متن مستقیم HTML یا متن فشرده شده با GZIP+Base64 (با پیشوند QBOZ:)
        val decodedHtml = try {
            if (rawPayload.startsWith("QBOZ:")) {
                val compressed = Base64.decode(rawPayload.removePrefix("QBOZ:"), Base64.DEFAULT)
                GZIPInputStream(ByteArrayInputStream(compressed)).bufferedReader(Charsets.UTF_8).use { it.readText() }
            } else if (rawPayload.startsWith("data:text/html;base64,", ignoreCase = true)) {
                val b64 = rawPayload.substringAfter(",")
                String(Base64.decode(b64, Base64.DEFAULT), Charsets.UTF_8)
            } else {
                rawPayload.trim()
            }
        } catch (e: Exception) {
            rawPayload.trim()
        }

        val lower = decodedHtml.lowercase()
        val isValidHtml = lower.contains("<html") || lower.contains("<!doctype html") || lower.contains("<body") || lower.contains("<div") || lower.contains("<script")

        if (!isValidHtml) {
            Toast.makeText(this, "این کد QR حاوی ساختار معتبر HTML نیست!", Toast.LENGTH_LONG).show()
            return
        }

        if (decodedHtml.contains("QBO-0")) {
            savePermanentHome(decodedHtml)
            isViewingTempPage = false
            renderHtmlInWebView(decodedHtml)
            Toast.makeText(this, "صفحه اصلی (QBO-0) با موفقیت جایگزین و دائمی شد!", Toast.LENGTH_LONG).show()
        } else {
            isViewingTempPage = true
            renderHtmlInWebView(decodedHtml)
            Toast.makeText(this, "اجرای صفحه لوکال موقت (با دکمه Back به خانه برگردید)", Toast.LENGTH_SHORT).show()
        }
    }
}
"""
}

for path, content in files.items():
    dir_name = os.path.dirname(path)
    if dir_name:
        os.makedirs(dir_name, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)

print("Project structure generated successfully!")

plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
}

android {
    namespace = "com.example.qboweb"
    compileSdk = 34

    defaultConfig {
        applicationId = "com.example.qboweb"
        minSdk = 24 // قابل نصب روی اندروید 7 به بالا (بیش از 97 درصد گوشی ها)
        targetSdk = 34
        versionCode = 1
        versionName = "1.0"
    }

    buildTypes {
        release {
            // فعال سازی فشرده سازی شدید برای کاهش حجم APK به زیر 2 مگابایت
            isMinifyEnabled = true
            isShrinkResources = true
            proguardFiles(getDefaultProguardFile("proguard-android-optimize.txt"), "proguard-rules.pro")
        }
    }
    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_1_8
        targetCompatibility = JavaVersion.VERSION_1_8
    }
    kotlinOptions {
        jvmTarget = "1.8"
    }
}

dependencies {
    implementation("androidx.core:core-ktx:1.12.0")
    implementation("androidx.appcompat:appcompat:1.6.1")
    implementation("com.google.android.material:material:1.11.0")
    // اسکنر فوق سبک سیستمی گوگل بدون نیاز به مجوز دوربین
    implementation("com.google.android.gms:play-services-code-scanner:16.1.0")
}

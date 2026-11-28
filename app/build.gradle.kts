plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
}

android {
    namespace = "dev.chimeranova.app"
    compileSdk = 35

    defaultConfig {
        applicationId = "dev.chimeranova.app"
        minSdk = 30
        targetSdk = 35
        versionCode = 5
        versionName = "1.3.0-cloud-hybrid"

        ndk {
            abiFilters += setOf("armeabi-v7a", "arm64-v8a")
        }
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }

    kotlinOptions {
        jvmTarget = "17"
    }

    packaging {
        jniLibs {
            useLegacyPackaging = false
        }
    }
}

dependencies {
    implementation("androidx.webkit:webkit:1.12.1")
}
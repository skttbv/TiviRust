plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
}

// Versión exacta de Media3: 1.6.1 (Google Maven, estable, minCompileSdk 35; ver README).
val media3Version = "1.6.1"

android {
    namespace = "org.tivirust.spike.playback"
    compileSdk = 35

    defaultConfig {
        applicationId = "org.tivirust.spike.playback"
        minSdk = 29
        targetSdk = 35
        versionCode = 1
        versionName = "0.1.0-spike"
        buildConfigField("String", "MEDIA3_VERSION", "\"$media3Version\"")
    }

    buildFeatures {
        buildConfig = true
    }

    buildTypes {
        debug {
            isMinifyEnabled = false
        }
        release {
            isMinifyEnabled = false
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
    implementation(kotlin("stdlib"))
    // Media3 (Apache-2.0). Módulos mínimos para reproducir HLS y progresivo/MP4 con PlayerView.
    implementation("androidx.media3:media3-common:$media3Version")
    implementation("androidx.media3:media3-datasource:$media3Version")
    implementation("androidx.media3:media3-exoplayer:$media3Version")
    implementation("androidx.media3:media3-exoplayer-hls:$media3Version")
    implementation("androidx.media3:media3-ui:$media3Version")
}

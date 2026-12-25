import org.jetbrains.kotlin.gradle.dsl.JvmTarget

plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
}

android {
    namespace = "dev.tivirust.spike.jni"
    compileSdk = 35

    // Pinned so AGP can locate the NDK used to build the prebuilt .so files
    // (and for its own native-library stripping step); there is no CMake or
    // externalNativeBuild here, the Rust .so files come from build.sh.
    ndkVersion = "27.1.12297006"

    defaultConfig {
        applicationId = "dev.tivirust.spike.jni"
        minSdk = 24
        targetSdk = 35
        versionCode = 1
        versionName = "0.1.0-spike"
        ndk {
            abiFilters += listOf("arm64-v8a", "armeabi-v7a")
        }
    }

    signingConfigs {
        create("dev") {
            // Development-only material, supplied from the ignored local
            // environment (source local/wave2-ffi/dev-signing/env.sh).
            val keystore = System.getenv("TIVIRUST_DEV_KEYSTORE")
                ?: error("TIVIRUST_DEV_KEYSTORE is not set (source local/wave2-ffi/dev-signing/env.sh)")
            storeFile = file(keystore)
            storePassword = System.getenv("TIVIRUST_DEV_KEYSTORE_PASSWORD")
            keyAlias = System.getenv("TIVIRUST_DEV_KEY_ALIAS")
            keyPassword = System.getenv("TIVIRUST_DEV_KEY_PASSWORD")
        }
    }

    buildTypes {
        release {
            isMinifyEnabled = false
            isShrinkResources = false
            // Intentionally unsigned at the Gradle level. AGP signs with a
            // randomized RSA-PSS v2 signature block, which makes two clean
            // builds hash differently. build.sh signs the unsigned APK
            // afterwards with apksigner (deterministic PKCS#1 v1.5, v2 only)
            // so the APK hash is stable and the result can be compared.
            signingConfig = null
        }
        debug {
            // Same dev key, so no ~/.android/debug.keystore is ever created.
            signingConfig = signingConfigs.getByName("dev")
        }
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }

    sourceSets["main"].apply {
        // Built by build.sh into rust/target (ignored). No .so lives in Git.
        jniLibs.srcDir("../../rust/target/jniLibs")
        // Shared synthetic fixtures, also included by the Rust unit tests.
        assets.srcDir("../../fixtures")
    }

    packaging {
        jniLibs {
            // Store .so uncompressed (default with minSdk >= 23); explicit so
            // the packaging comparison can read it from the build file.
            useLegacyPackaging = false
        }
    }

    buildFeatures {
        buildConfig = false
    }
}

kotlin {
    compilerOptions {
        jvmTarget.set(JvmTarget.JVM_17)
    }
}

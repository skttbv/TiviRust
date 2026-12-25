import org.jetbrains.kotlin.gradle.dsl.JvmTarget

plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
}

android {
    namespace = "dev.tivirust.spike.packaging"
    compileSdk = 35
    buildToolsVersion = "35.0.0"

    defaultConfig {
        applicationId = "dev.tivirust.spike.packaging"
        minSdk = 24
        targetSdk = 35
        versionCode = 1
        versionName = "0.1.0-spike"
    }

    // Release is intentionally left UNSIGNED here. AGP's integrated signing
    // produced different v2 signature bytes on two clean builds (RSA-PSS
    // randomness; see docs/spikes/packaging.md), so build.sh signs the
    // aligned unsigned APK per ABI with external `apksigner` instead.
    buildTypes {
        release {
            isMinifyEnabled = false
            isShrinkResources = false
            // Do NOT embed Git/VCS metadata (META-INF/version-control-info.textproto).
            // In a git worktree AGP 8.7.3 reports NO_SUPPORTED_VCS_FOUND, but in a
            // normal checkout or CI it would embed the commit SHA and make the APK
            // change on every commit. Keeping it out makes the output independent
            // of Git state (verified: the entry is absent from the APK).
            vcsInfo.include = false
        }
    }

    // Two separate APKs, one per ABI, no universal APK. Each contains only the
    // native library built for its ABI (see build.sh and the APK inspection).
    splits {
        abi {
            isEnable = true
            reset()
            include("arm64-v8a", "armeabi-v7a")
            isUniversalApk = false
        }
    }

    sourceSets {
        getByName("main") {
            // Canonical synthetic fixtures live in spikes/packaging/fixtures/
            // and are packaged as APK assets (assets/valid.invalid.m3u, ...).
            assets.srcDir("../../fixtures")
        }
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }

    kotlin {
        compilerOptions {
            jvmTarget.set(JvmTarget.JVM_17)
        }
    }

    buildFeatures {
        buildConfig = false
        aidl = false
        renderScript = false
        shaders = false
        resValues = false
    }

    packaging {
        jniLibs {
            useLegacyPackaging = false
        }
    }
}

dependencies {
    // Kotlin runtime bundled in the APK. The Kotlin Gradle plugin would add it
    // transitively; it is pinned explicitly so the SBOM records a fixed version.
    implementation("org.jetbrains.kotlin:kotlin-stdlib:2.1.20")
}

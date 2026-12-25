// Root build script for the packaging spike. Plugin versions are pinned here
// (no dynamic versions, no version catalog) so the toolchain is explicit.
plugins {
    id("com.android.application") version "8.7.3" apply false
    id("org.jetbrains.kotlin.android") version "2.1.20" apply false
}

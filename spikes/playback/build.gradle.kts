// Plugins con versiones fijadas (ver README, sección «Versiones y licencias»).
plugins {
    id("com.android.application") version "8.7.3" apply false
    id("org.jetbrains.kotlin.android") version "2.0.21" apply false
}

// Salidas de build fuera del árbol versionado: local/wave2-playback/build/ (ignorado por Git).
// `gradlew` exporta TIVIRUST_W2_LOCAL; si se invoca Gradle directamente se usa ../../local/wave2-playback.
val localRoot: File =
    System.getenv("TIVIRUST_W2_LOCAL")?.let { File(it) }
        ?: rootProject.file("../../local/wave2-playback")

allprojects {
    val projectKey = if (path == ":") "root" else path.removePrefix(":").replace(':', '-')
    layout.buildDirectory.set(localRoot.resolve("build/$projectKey"))
}

tasks.register<Delete>("clean") {
    group = "build"
    description = "Borra las salidas de build de la spike en local/wave2-playback/build."
    delete(localRoot.resolve("build"))
}

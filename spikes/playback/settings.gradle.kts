// TiviRust · spike de reproducción Media3 (S7, ola 2).
// Proyecto Gradle independiente: no forma parte de la app de producto ni decide la shell de UI.
pluginManagement {
    repositories {
        google()
        mavenCentral()
    }
}

dependencyResolutionManagement {
    repositoriesMode.set(RepositoriesMode.FAIL_ON_PROJECT_REPOS)
    repositories {
        google()
        mavenCentral()
    }
}

rootProject.name = "tivirust-playback-spike"
include(":app")

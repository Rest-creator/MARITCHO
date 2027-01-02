import java.util.Base64
import java.util.Properties

plugins {
    id("com.android.application")
    // The Flutter Gradle Plugin must be applied after the Android and Kotlin Gradle plugins.
    id("dev.flutter.flutter-gradle-plugin")
}

// The upload key for Google Play. Never in git: either android/key.properties, or the file named by
// MARITCHO_KEY_PROPERTIES (tool/build_release.sh sets it).
val uploadKey = Properties().apply {
    val file = System.getenv("MARITCHO_KEY_PROPERTIES")?.let { File(it) } ?: rootProject.file("key.properties")
    if (file.exists()) file.inputStream().use { load(it) }
}

// A release without the key can never be updated, and one without the live address can't reach
// any server. Both install fine, so they stop here instead.
gradle.taskGraph.whenReady {
    val isRelease = allTasks.any { it.project == project && it.name in listOf("packageRelease", "packageReleaseBundle") }
    if (isRelease) {
        if (uploadKey.isEmpty) throw GradleException("No upload key. Build with tool/build_release.sh.")
        val defines = (project.findProperty("dart-defines") as String?).orEmpty().split(",")
            .filter { it.isNotEmpty() }.map { String(Base64.getDecoder().decode(it)) }
        if (defines.none { it.startsWith("API_BASE_URL=https://") }) {
            throw GradleException("No live API_BASE_URL. Build with tool/build_release.sh.")
        }
    }
}

android {
    namespace = "com.maritcho.mobile"
    compileSdk = flutter.compileSdkVersion
    ndkVersion = flutter.ndkVersion

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }

    defaultConfig {
        // Fixed for good once Google Play has the first upload.
        applicationId = "com.maritcho.mobile"
        // You can update the following values to match your application needs.
        // For more information, see: https://flutter.dev/to/review-gradle-config.
        minSdk = flutter.minSdkVersion
        targetSdk = flutter.targetSdkVersion
        // Uses the version code from pubspec.yaml. When using split APKs, 1000 * ABI_VERSION
        // is added automatically by Flutter. (https://developer.android.com/studio/build/configure-apk-splits#configure-APK-versions)
        // You can force using the value of versionCode by specifying the `-P force-version-code-ignoring-abi=true`
        // flag during build.
        versionCode = flutter.versionCode
        versionName = flutter.versionName
    }

    signingConfigs {
        if (!uploadKey.isEmpty) {
            create("upload") {
                storeFile = file(uploadKey.getProperty("storeFile"))
                storePassword = uploadKey.getProperty("storePassword")
                keyAlias = uploadKey.getProperty("keyAlias")
                keyPassword = uploadKey.getProperty("keyPassword")
            }
        }
    }

    buildTypes {
        release {
            signingConfig = signingConfigs.findByName("upload")
        }
    }
}

kotlin {
    compilerOptions {
        jvmTarget = org.jetbrains.kotlin.gradle.dsl.JvmTarget.JVM_17
    }
}

flutter {
    source = "../.."
}

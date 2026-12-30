plugins {
    id("com.android.application")
}

android {
    namespace = "com.custom.macos27.iconpack"
    compileSdk = 35

    defaultConfig {
        applicationId = "com.custom.macos27.iconpack"
        minSdk = 24
        targetSdk = 35
        versionCode = 1
        versionName = "1.0"
    }

    buildTypes {
        release {
            isMinifyEnabled = false
            signingConfig = signingConfigs.getByName("debug")
        }
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
}

plugins {
    id("com.android.application")
}

android {
    namespace = "com.storytellerassistant.mobile"
    compileSdk = 37

    defaultConfig {
        applicationId = "com.storytellerassistant.mobile"
        minSdk = 26
        targetSdk = 37
        versionCode = 1
        versionName = "0.1.0"
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }

    testOptions {
        unitTests.isReturnDefaultValues = true
    }
}

dependencies {
    testImplementation("junit:junit:4.13.2")
}

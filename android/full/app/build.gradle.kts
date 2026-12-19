plugins {
    id("com.android.application")
    id("com.chaquo.python")
}

android {
    namespace = "studio.lport.atelier"
    compileSdk = 36
    defaultConfig {
        applicationId = "studio.lport.atelier"
        minSdk = 29
        targetSdk = 36
        versionCode = 5
        versionName = "1.0.0"
        ndk { abiFilters += "arm64-v8a" }
    }
    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
    packaging {
        jniLibs {
            useLegacyPackaging = true
        }
    }
    signingConfigs {
        getByName("debug") {
            // 部分国产安装器只认 META-INF v1 签名，按 DSH-Android 的做法三种都带上。
            enableV1Signing = true
            enableV2Signing = true
            enableV3Signing = true
        }
    }
    buildTypes {
        debug {
            signingConfig = signingConfigs.getByName("debug")
        }
        release {
            isMinifyEnabled = false
            signingConfig = signingConfigs.getByName("debug")
        }
    }
    lint { abortOnError = false }
}

chaquopy {
    defaultConfig {
        version = "3.13"
        buildPython(System.getenv("ATELIER_BUILD_PYTHON") ?: "python3")
        pip {
            install("flask==3.1.2")
            install("flask-sqlalchemy==3.1.1")
            install("pymysql==1.1.1")
            install("marshmallow==3.21.3")
            install("certifi")
        }
    }
}

// Flutter's own Android module. Must NOT be detected as a separate native Android app.
plugins {
    id("com.android.application")
    id("kotlin-android")
    id("dev.flutter.flutter-gradle-plugin")
}
android { namespace = "com.example.demo" }

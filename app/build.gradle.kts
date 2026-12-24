plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
    id("org.jetbrains.kotlin.plugin.compose")
}

android {
    namespace = "com.axiomaticroute.homescreen"
    compileSdk = 36
    defaultConfig {
        applicationId = "com.axiomaticroute.homescreen"
        minSdk = 26
        targetSdk = 36
        versionCode = 4
        versionName = "0.4.0"
        // Where the phone looks for new tiles and games. Override for testing: -PcontentUrl=http://10.0.2.2:8000/
        val url = (project.findProperty("contentUrl") as String?) ?: "https://raw.githubusercontent.com/MisterKelley/moms_phone/main/content/"
        buildConfigField("String", "CONTENT_URL", "\"$url\"")
    }
    // The same files the phone downloads later are built in, so everything works from the first start, offline
    sourceSets["main"].assets.srcDir("../content")
    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
    kotlinOptions { jvmTarget = "17" }
    buildFeatures { compose = true; buildConfig = true }
    packaging { resources.excludes += "/META-INF/{AL2.0,LGPL2.1}" }
}

dependencies {
    implementation(platform("androidx.compose:compose-bom:2025.05.00"))
    implementation("androidx.compose.ui:ui")
    implementation("androidx.compose.foundation:foundation")
    implementation("androidx.compose.material3:material3")
    implementation("androidx.activity:activity-compose:1.10.1")
    implementation("androidx.core:core-ktx:1.16.0")
    implementation("androidx.lifecycle:lifecycle-runtime-compose:2.9.0")
    implementation("org.jetbrains.kotlinx:kotlinx-coroutines-android:1.10.2")
    implementation("androidx.media3:media3-exoplayer:1.8.0")
    implementation("androidx.media3:media3-session:1.8.0")
    testImplementation("junit:junit:4.13.2")
    testImplementation("org.json:json:20240303") // android.jar only has stubs
}

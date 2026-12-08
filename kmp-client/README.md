# Roadslug Kotlin Multiplatform app

This app targets Android, iOS, desktop (JVM), and web (Kotlin/Wasm), built with the [Kotlin Toolchain](https://kotlin-toolchain.org/latest/). The toolchain is currently alpha.

- `androidApp/` contains the Android application.
- `desktopApp/` contains the desktop JVM application.
- `iosApp/` contains the iOS application.
- `shared/` contains Compose UI, the Roadslug API client, and platform-specific API base URLs.
- `webApp/` contains the web application, compiled to WebAssembly with Kotlin/Wasm.

The generated `kotlin` and `kotlin.bat` wrappers use the project's pinned Kotlin Toolchain version.

## Run

Start the Django API from `../backend` first. The client calls `POST /api/analyze/` and shows the returned evidence excerpts, confidence limits, and challenge suggestions. The development API base URL is platform-specific:

- Android emulator: `http://10.0.2.2:8000`
- iOS Simulator: `http://localhost:8000`
- Desktop and web: `http://127.0.0.1:8000`

On Windows, run from this directory:

```powershell
.\kotlin.bat run -m desktopApp
.\kotlin.bat run -m webApp
.\kotlin.bat test
```

Android builds require the Android SDK and accepted Android SDK licenses. Building and running the iOS target requires macOS and Xcode. For web, add the app's local origin to the Django `CORS_ALLOWED_ORIGINS` setting. The Android cleartext exception is limited to the emulator host bridge; use HTTPS for deployed APIs.

Read the root [README](../README.md) for backend setup, research, and evidence limitations.

# Myohm for Android

Open this directory in Android Studio with JDK 17 and Android SDK 34 installed. To build a debug APK from a terminal, run:

```sh
./gradlew :app:assembleDebug
```

On Windows use `gradlew.bat`. Install on an Android device, grant the Bluetooth permissions requested by the app and follow the [first measurement guide](../README.md). For integration work, see the [BLE reference](../../firmware/nrf5340_zephyr/docs/ble-protocol.md).

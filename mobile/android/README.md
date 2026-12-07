# Android companion

The Android MVP opens a project folder with Android's system folder picker,
browses Markdown files as read-only previews, and creates new Markdown notes in
the project's `Inbox` folder. It does not edit existing story files or generate
story prose.

## Requirements

- Android Studio with Android SDK Platform 37 installed
- Android 8 (API 26) or later to run the app

## Open and run in Android Studio

1. Open `mobile\android` as a project in Android Studio.
2. Allow Gradle to sync, then choose an emulator or connected Android phone and
   press **Run**.
3. In the app, choose **Open project folder** and select the project folder.
   Android remembers access so it can be reopened next time.

## Build and install without the Play Store

To create a debug APK, choose **Build > Build App Bundle(s) / APK(s) > Build
APK(s)** in Android Studio. The APK is written to:

`mobile\android\app\build\outputs\apk\debug\app-debug.apk`

Transfer that APK to the phone and open it to install, allowing installation
from that source when Android prompts. Alternatively, connect the phone with
USB debugging enabled and run the app from Android Studio. This debug APK is
for personal testing, not public distribution.

## Project storage and syncing

The app does not upload files or provide a cloud service. The Android file
picker grants access to a folder exposed by a storage provider. If that provider
offers OneDrive, Google Drive, Dropbox, or another synced folder, the provider
is responsible for syncing it and making files available offline. Availability
and write support depend on the provider. Keep a backup and avoid editing the
same file on desktop and phone at the same time.

The first version only browses existing Markdown and creates new Inbox notes.
It does not edit or overwrite existing story documents.

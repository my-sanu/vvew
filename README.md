# Colour Eye Android project

This is a starter Android project for a video-to-colour-ASCII player.

## Build
The included GitHub Actions workflow builds a debug APK when you push this project to a GitHub repository or run the workflow manually.

1. Create a GitHub repository and upload all files in this folder.
2. Open the repository's **Actions** tab.
3. Select **Build Colour Eye APK** and tap **Run workflow**.
4. When it finishes, open the run and download the `Colour-Eye-debug-apk` artifact.
5. Extract the artifact ZIP to get the APK.

## Important
- This is a starter project, not a prebuilt APK.
- It requires a cloud/Linux Android build environment; Pydroid 3 cannot directly package this project as an APK.
- The video picker uses Android's document picker. Test with ordinary MP4 files first.
- OpenCV + Kivy Android builds can need dependency adjustments depending on the Android NDK/python-for-android versions.

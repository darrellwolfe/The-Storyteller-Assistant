# Release Process

This repository publishes stable and beta-test builds through a tag-triggered
GitHub Actions workflow. The public download site is served from the
`pages/` directory.

## One-time GitHub configuration

1. The Pages workflow enables the repository's GitHub Pages site and selects
   **GitHub Actions** as the build source on its first successful deployment.
   If organization policy blocks this, configure the same settings manually in
   **Settings > Pages**. The deployed address is:
   `https://darrellwolfe.github.io/The-Storyteller-Assistant/`.
2. In **Settings > Collaborators and teams**, keep the collaborator list empty
   unless another account must have write access. Public cloning does not grant
   push permission. Only the owner and explicitly added collaborators can push.
3. Protect `main` with a branch ruleset that requires a pull request, requires
   the `windows` CI check, restricts force pushes and branch deletion, and
   limits bypass to `darrellwolfe`.
4. Add these Actions secrets:
   - `ANDROID_KEYSTORE_BASE64`: base64-encoded persistent release keystore
   - `ANDROID_KEYSTORE_PASSWORD`: keystore password
   - `ANDROID_KEY_ALIAS`: release key alias
   - `ANDROID_KEY_PASSWORD`: release key password
5. Optionally add these Windows code-signing secrets:
   - `WINDOWS_CERT_BASE64`: base64-encoded Authenticode PFX certificate
   - `WINDOWS_CERT_PASSWORD`: PFX password

The Android key is mandatory for an official tagged Release. Keep the original
keystore and passwords outside the repository in protected backup storage.
Replacing the key prevents an installed Android build from upgrading to an
APK signed by a different key.

Without the optional Windows certificate, releases are still generated but
Windows may display an unknown-publisher or SmartScreen reputation warning.
Never commit a certificate or keystore.

## Versioning

Update the matching version values before a Release:

- `storyteller/__init__.py`
- `pyproject.toml`
- `scripts/inno_setup.iss` fallback
- Android `build.gradle.kts` fallback

Use semantic versions:

- Stable: `v0.2.1`
- Alpha: `v0.3.0-alpha.1`
- Beta: `v0.3.0-beta.1`

Stable tags publish normal GitHub Releases. Alpha and beta tags publish GitHub
prereleases. The Pages site shows prerelease downloads in a separate beta
testing section. Desktop beta testers select **Help > Update Channel > Beta**.

## Publish a Release

1. Merge tested changes into `main`.
2. Confirm the version and append the release entry to `Revisions.md`.
3. Create and push the version tag:

   ```powershell
   git tag v0.2.1
   git push origin v0.2.1
   ```

4. The `Release` workflow builds:
   - `The-Storyteller-Assistant-Setup.exe`
   - `Storyteller-Android.apk`
   - `SHA256SUMS.txt`
   - If `WINDOWS_CERT_BASE64` and `WINDOWS_CERT_PASSWORD` are configured in
     repository Actions secrets, the installer receives an Authenticode
     signature. Without them, the installer is published unsigned.
5. Confirm the workflow, GitHub Release assets, checksums, and download site.
6. Install the generated Windows installer and Android APK on at least one
   clean device before announcing the Release.

To build a tag after its initial workflow failed, select **Actions > Release >
Run workflow**, enter the existing tag (for example `v0.3.7`), and run it from
the updated default branch. This manual path uses the updated release workflow
and does not require recreating or moving the tag.

Do not replace an APK with a build signed by another key or overwrite an
existing release asset with a different binary.

## Desktop update behavior

Release installations check for updates on startup once per day,
and users can check immediately from **Help > Check for Updates**. The updater:

1. reads public GitHub Release metadata,
2. selects the configured Stable or Beta channel,
3. downloads the Windows installer and checksum manifest,
4. validates SHA-256 before presenting the installer,
5. saves pending work and closes the app,
6. launches the normal installer.

No story files, logs, or project metadata are uploaded during update checks.

## Feedback

Users submit feedback through the repository's issue form. It requires GitHub
sign-in, prevents blank issues, and warns users not to include private story
content. Email is intentionally not embedded in the application or APK.

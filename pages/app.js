const repository = "darrellwolfe/The-Storyteller-Assistant";
const releasesUrl = `https://github.com/${repository}/releases`;
const latestAndroidUrl =
  `https://github.com/${repository}/releases/latest/download/Storyteller-Android.apk`;
const latestWindowsUrl =
  `https://github.com/${repository}/releases/latest/download/The-Storyteller-Assistant-Setup.exe`;
const releaseState = document.querySelector("#release-state");
const stableWindows = document.querySelector("#stable-windows");
const stableAndroid = document.querySelector("#stable-android");
const betaSection = document.querySelector("#beta-section");

function assetUrl(release, filename) {
  const asset = release.assets.find((item) => item.name === filename);
  return asset ? asset.browser_download_url : null;
}

function androidBrowserIntent(directUrl) {
  const parsed = new URL(directUrl);
  const fallback = encodeURIComponent(directUrl);
  return (
    `intent://${parsed.host}${parsed.pathname}${parsed.search}` +
    `#Intent;scheme=${parsed.protocol.replace(":", "")};` +
    "action=android.intent.action.VIEW;" +
    "category=android.intent.category.BROWSABLE;" +
    `S.browser_fallback_url=${fallback};end`
  );
}

function setStableDownload(link, url, availableLabel, fallbackLabel) {
  link.href = url || releasesUrl;
  link.textContent = url ? availableLabel : fallbackLabel;
}

function prepareDirectDownload(link, filename) {
  link.setAttribute("rel", "noopener");
  link.addEventListener("click", (event) => {
    const directUrl = link.href;
    if (/Android/i.test(navigator.userAgent) && /^https:/i.test(directUrl)) {
      event.preventDefault();
      const externalUrl = androidBrowserIntent(directUrl);
      releaseState.textContent =
        "Opening the Android browser for the APK download...";
      window.location.href = externalUrl;
      return;
    }
    if (!/^https:/i.test(directUrl)) return;
    link.setAttribute("download", filename);
    releaseState.textContent =
      `Download started: ${filename}. Check browser downloads if it does not open automatically.`;
  });
}

prepareDirectDownload(
  stableAndroid,
  "Storyteller-Android.apk"
);
prepareDirectDownload(
  stableWindows,
  "The-Storyteller-Assistant-Setup.exe"
);

async function loadReleases() {
  try {
    const response = await fetch(
      `https://api.github.com/repos/${repository}/releases?per_page=20`,
      { headers: { Accept: "application/vnd.github+json" } }
    );
    if (!response.ok) throw new Error(`GitHub returned ${response.status}`);
    const releases = (await response.json()).filter((release) => !release.draft);
    const stable = releases.find((release) => !release.prerelease);
    const beta = releases.find((release) => release.prerelease);
    const stableWindowsUrl =
      stable && assetUrl(stable, "The-Storyteller-Assistant-Setup.exe")
        ? latestWindowsUrl
        : null;
    const stableAndroidUrl =
      stable && assetUrl(stable, "Storyteller-Android.apk")
        ? latestAndroidUrl
        : null;

    setStableDownload(
      stableWindows,
      stableWindowsUrl,
      "Download Windows installer",
      "View Windows downloads"
    );
    setStableDownload(
      stableAndroid,
      stableAndroidUrl,
      "Download Android APK",
      "View Android downloads"
    );

    if (!stable) {
      releaseState.textContent =
        "No stable release is published yet. Preview available releases or check back soon.";
    } else if (!stableWindowsUrl || !stableAndroidUrl) {
      releaseState.textContent = `Current stable release: ${
        stable.name || stable.tag_name
      }. One or more download assets are unavailable; use All releases.`;
    } else {
      releaseState.textContent = `Current stable release: ${
        stable.name || stable.tag_name
      }`;
    }

    if (!beta) return;
    const windows = assetUrl(beta, "The-Storyteller-Assistant-Setup.exe");
    const android = assetUrl(beta, "Storyteller-Android.apk");
    if (!windows || !android) return;

    document.querySelector("#beta-name").textContent = beta.name || beta.tag_name;
    const betaWindows = document.querySelector("#beta-windows");
    const betaAndroid = document.querySelector("#beta-android");
    betaWindows.href = windows;
    betaAndroid.href = android;
    prepareDirectDownload(betaWindows, "The-Storyteller-Assistant-Beta-Setup.exe");
    prepareDirectDownload(betaAndroid, "Storyteller-Beta-Android.apk");
    betaSection.hidden = false;
  } catch (error) {
    setStableDownload(
      stableWindows,
      null,
      "Download Windows installer",
      "View Windows downloads"
    );
    setStableDownload(
      stableAndroid,
      null,
      "Download Android APK",
      "View Android downloads"
    );
    releaseState.textContent =
      "Release status is unavailable. Use the download buttons to view published releases.";
  }
}

loadReleases();

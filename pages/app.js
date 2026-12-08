const repository = "darrellwolfe/The-Storyteller-Assistant";
const releaseState = document.querySelector("#release-state");
const betaSection = document.querySelector("#beta-section");

function assetUrl(release, filename) {
  const asset = release.assets.find((item) => item.name === filename);
  return asset ? asset.browser_download_url : null;
}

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

    releaseState.textContent = stable
      ? `Current stable release: ${stable.name || stable.tag_name}`
      : "Stable downloads will appear after the first tagged release.";

    if (!beta) return;
    const windows = assetUrl(beta, "The-Storyteller-Assistant-Setup.exe");
    const android = assetUrl(beta, "Storyteller-Android.apk");
    if (!windows || !android) return;

    document.querySelector("#beta-name").textContent = beta.name || beta.tag_name;
    document.querySelector("#beta-windows").href = windows;
    document.querySelector("#beta-android").href = android;
    betaSection.hidden = false;
  } catch (error) {
    releaseState.textContent =
      "Use the download buttons, or open All releases if a download is not yet published.";
  }
}

loadReleases();

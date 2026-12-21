(function () {
  "use strict";

  const releases = [
    { key: "android", file: "MobileController.apk", link: "android-download", status: "android-status", url: "downloads/MobileController.apk" },
    { key: "windows", file: "DesktopController-Setup-1.0.0.exe", link: "windows-download", status: "windows-status", url: "downloads/DesktopController-Setup-1.0.0.exe" }
  ];

  async function checkRelease(release, manifest) {
    const link = document.getElementById(release.link);
    const status = document.getElementById(release.status);
    const entry = manifest[release.key];
    if (!entry || entry.available !== true || entry.file !== release.file) {
      link.removeAttribute("href");
      link.setAttribute("aria-disabled", "true");
      link.setAttribute("tabindex", "-1");
      link.classList.add("is-unavailable");
      status.textContent = "Release package not published";
      status.classList.remove("available");
      return false;
    }

    try {
      const response = await fetch(release.url, { method: "HEAD", cache: "no-store" });
      const length = Number(response.headers.get("content-length"));
      const available = response.ok && length > 0;
      if (!available) throw new Error("Release file is missing");
      link.href = release.url;
      link.removeAttribute("aria-disabled");
      link.removeAttribute("tabindex");
      link.classList.remove("is-unavailable");
      status.textContent = `${(length / 1048576).toFixed(1)} MB · Ready to download`;
      status.classList.add("available");
      return true;
    } catch (_error) {
      link.removeAttribute("href");
      link.setAttribute("aria-disabled", "true");
      link.setAttribute("tabindex", "-1");
      link.classList.add("is-unavailable");
      status.textContent = "Release package not published";
      status.classList.remove("available");
      return false;
    }
  }

  fetch("downloads/releases.json", { cache: "no-store" })
    .then((response) => response.ok ? response.json() : {})
    .catch(() => ({}))
    .then((manifest) => Promise.all(releases.map((release) => checkRelease(release, manifest))))
    .then((availability) => {
    const note = document.getElementById("release-note");
    note.textContent = availability.every(Boolean)
      ? "Verified release files are available for direct download."
      : "Downloads will be enabled when verified release files are published.";
  });

  document.querySelectorAll(".download-link").forEach((link) => {
    link.addEventListener("click", (event) => {
      if (link.getAttribute("aria-disabled") === "true") event.preventDefault();
    });
  });

  const revealItems = document.querySelectorAll(".reveal");
  if ("IntersectionObserver" in window) {
    const observer = new IntersectionObserver((entries, currentObserver) => {
      entries.forEach((entry) => {
        if (!entry.isIntersecting) return;
        entry.target.classList.add("is-visible");
        currentObserver.unobserve(entry.target);
      });
    }, { threshold: 0.12 });
    revealItems.forEach((item) => observer.observe(item));
  } else {
    revealItems.forEach((item) => item.classList.add("is-visible"));
  }
})();
// NurtureCare client-side helpers: PWA registration, offline banner, Web Speech API

(function () {
  // Register Service Worker for offline caching
  if ("serviceWorker" in navigator) {
    window.addEventListener("load", function () {
      navigator.serviceWorker.register("/sw.js").catch(function () {});
    });
  }

  // Offline status indicator
  function updateOnlineStatus() {
    var banner = document.getElementById("offline-banner");
    if (!banner) return;
    if (navigator.onLine) {
      banner.classList.add("hidden");
    } else {
      banner.classList.remove("hidden");
    }
  }
  window.addEventListener("online", updateOnlineStatus);
  window.addEventListener("offline", updateOnlineStatus);
  document.addEventListener("DOMContentLoaded", updateOnlineStatus);

  // Read-aloud using Web Speech API
  window.nurtureReadAloud = function (langCode) {
    if (!("speechSynthesis" in window)) {
      alert("Read aloud is not supported on this browser.");
      return;
    }
    var btn = document.getElementById("read-aloud-btn");
    if (window.speechSynthesis.speaking) {
      window.speechSynthesis.cancel();
      if (btn) btn.setAttribute("data-speaking", "false");
      return;
    }
    var contentEl = document.getElementById("readable-content");
    if (!contentEl) return;

    var text = contentEl.innerText.trim();
    if (!text) return;

    var utterance = new SpeechSynthesisUtterance(text);
    var langMap = {
      en: "en-IN",
      hi: "hi-IN",
      kn: "kn-IN"
    };
    utterance.lang = langMap[langCode] || "en-IN";
    utterance.rate = 0.92;

    utterance.onend = function () {
      if (btn) btn.setAttribute("data-speaking", "false");
    };
    utterance.onerror = function () {
      if (btn) btn.setAttribute("data-speaking", "false");
    };

    if (btn) btn.setAttribute("data-speaking", "true");
    window.speechSynthesis.speak(utterance);
  };
})();

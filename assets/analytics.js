/* 轻量访问统计：默认关闭，无 Cookie，尊重 Do Not Track / GPC。
 * 配置见 analytics.config.js；不要在页面里直接写统计代码。 */
(function () {
  "use strict";

  var cfg = window.XS_ANALYTICS || {};
  var provider = String(cfg.provider || "none").toLowerCase();
  var debug = !!cfg.debug;
  var dnt =
    navigator.doNotTrack === "1" ||
    window.doNotTrack === "1" ||
    navigator.globalPrivacyControl === true;

  function has(key) {
    return typeof cfg[key] === "string" && cfg[key].trim() !== "";
  }

  var ready = false;
  if (!dnt) {
    if (provider === "umami") ready = has("websiteId");
    else if (provider === "goatcounter") ready = has("site");
    else if (provider === "plausible") ready = has("domain");
    else if (provider === "cloudflare") ready = has("token");
  }

  function log() {
    if (debug && window.console) {
      console.log.apply(console, ["[analytics]"].concat([].slice.call(arguments)));
    }
  }

  function inject(src, attrs) {
    var el = document.createElement("script");
    el.src = src;
    el.defer = true;
    Object.keys(attrs || {}).forEach(function (key) {
      el.setAttribute(key, attrs[key]);
    });
    document.head.appendChild(el);
    log("load", src);
  }

  var track = function () {};

  if (ready) {
    if (provider === "umami") {
      var host = (cfg.host || "https://cloud.umami.is").replace(/\/+$/, "");
      inject(host + "/script.js", {
        "data-website-id": cfg.websiteId,
        "data-auto-track": "true",
        "data-do-not-track": "true"
      });
      track = function (name, data) {
        if (window.umami && typeof window.umami.track === "function") {
          window.umami.track(name, data || {});
        }
      };
    } else if (provider === "goatcounter") {
      inject("https://gc.zgo.at/count.js", {
        "data-goatcounter": "https://" + cfg.site + ".goatcounter.com/count"
      });
      track = function (name, data) {
        if (window.goatcounter && typeof window.goatcounter.count === "function") {
          window.goatcounter.count({
            path: location.pathname + "#" + name,
            title: name,
            event: true
          });
        }
      };
    } else if (provider === "plausible") {
      inject(cfg.script || "https://plausible.io/js/script.js", {
        "data-domain": cfg.domain
      });
      track = function (name, data) {
        if (typeof window.plausible === "function") {
          window.plausible(name, { props: data || {} });
        }
      };
    } else if (provider === "cloudflare") {
      inject("https://static.cloudflareinsights.com/beacon.min.js", {
        "data-cf-beacon": JSON.stringify({ token: cfg.token })
      });
    }
  }

  function isDownload(href) {
    if (!href) return false;
    if (/\.(exe|msi|zip|7z|dmg)(\?|#|$)/i.test(href)) return true;
    return href.indexOf("/releases/") !== -1;
  }

  document.addEventListener(
    "click",
    function (event) {
      var node = event.target;
      var link = node && node.closest ? node.closest("a[href]") : null;
      if (!link) return;
      var href = link.getAttribute("href") || "";
      if (!isDownload(href)) return;
      var file = href.split("?")[0].split("#")[0].split("/").pop();
      track("download", { file: file, page: location.pathname });
      log("download", file);
    },
    true
  );

  window.XSAnalytics = {
    enabled: ready,
    provider: ready ? provider : "none",
    blocked: dnt,
    track: track,
    config: cfg
  };
  log("init", window.XSAnalytics.provider, "enabled=" + ready);
})();

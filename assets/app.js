/* 晓笙同学技术开发团队 · 站点交互（V3.0） */
(() => {
  const nav = document.getElementById("nav");
  const links = document.getElementById("navLinks");
  const toggle = document.querySelector("[data-menu]");
  const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  /* ---- sticky nav ------------------------------------------------------ */
  const onScroll = () => {
    if (nav) nav.classList.toggle("scrolled", window.scrollY > 12);
  };
  onScroll();
  window.addEventListener("scroll", onScroll, { passive: true });

  /* ---- mobile menu ----------------------------------------------------- */
  if (toggle && links) {
    const close = () => {
      links.classList.remove("open");
      if (nav) nav.classList.remove("open");
      document.querySelectorAll(".nav-drop.open").forEach((drop) => {
        drop.classList.remove("open");
        const btn = drop.querySelector("button");
        if (btn) btn.setAttribute("aria-expanded", "false");
      });
      toggle.setAttribute("aria-expanded", "false");
      toggle.setAttribute("aria-label", "打开菜单");
      document.body.classList.remove("menu-open");
    };
    toggle.addEventListener("click", () => {
      const open = !links.classList.contains("open");
      links.classList.toggle("open", open);
      if (nav) nav.classList.toggle("open", open);
      toggle.setAttribute("aria-expanded", String(open));
      toggle.setAttribute("aria-label", open ? "关闭菜单" : "打开菜单");
      document.body.classList.toggle("menu-open", open);
    });
    links.addEventListener("click", (event) => {
      if (event.target.closest("a")) close();
    });
    document.addEventListener("keydown", (event) => {
      if (event.key === "Escape") close();
    });
    window.addEventListener("resize", () => {
      if (window.innerWidth > 1080) close();
    });
  }

  /* ---- sub menu (mobile) ----------------------------------------------- */
  document.querySelectorAll(".nav-drop > button").forEach((btn) => {
    btn.addEventListener("click", () => {
      const drop = btn.parentElement;
      const open = !drop.classList.contains("open");
      drop.classList.toggle("open", open);
      btn.setAttribute("aria-expanded", String(open));
    });
  });

  /* ---- footer year ----------------------------------------------------- */
  const year = document.getElementById("year");
  if (year) year.textContent = String(new Date().getFullYear());

  /* ---- reveal on scroll ------------------------------------------------ */
  const items = document.querySelectorAll(".reveal");
  if (!("IntersectionObserver" in window) || reduceMotion) {
    items.forEach((el) => el.classList.add("on", "in"));
  } else {
    const io = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting) {
            entry.target.classList.add("on", "in");
            io.unobserve(entry.target);
          }
        });
      },
      { rootMargin: "0px 0px -8% 0px", threshold: 0.06 }
    );
    items.forEach((el) => io.observe(el));
    setTimeout(() => {
      items.forEach((el) => {
        const top = el.getBoundingClientRect().top;
        if (top < window.innerHeight * 1.1) el.classList.add("on", "in");
      });
    }, 1200);
  }

  /* ---- in-page anchors ------------------------------------------------- */
  document.querySelectorAll('a[href^="#"]').forEach((link) => {
    link.addEventListener("click", (event) => {
      const id = link.getAttribute("href");
      if (!id || id === "#") return;
      const target = document.querySelector(id);
      if (!target) return;
      event.preventDefault();
      const top = target.getBoundingClientRect().top + window.scrollY - 84;
      window.scrollTo({ top, behavior: reduceMotion ? "auto" : "smooth" });
      history.replaceState(null, "", id);
    });
  });

  /* ---- video reel ------------------------------------------------------ */
  const reel = document.querySelector("[data-reel]");
  if (!reel) return;

  const slides = Array.from(reel.querySelectorAll(".reel-slide"));
  const tabs = Array.from(reel.querySelectorAll(".reel-tab"));
  const videos = Array.from(reel.querySelectorAll("video"));
  const DURATION = 22000; // fallback ms per product
  const durations = videos.map(() => DURATION);
  videos.forEach((video, n) => {
    video.addEventListener("loadedmetadata", () => {
      if (video.duration && isFinite(video.duration)) durations[n] = video.duration * 1000;
    });
  });

  let index = 0;
  let elapsed = 0;
  let last = 0;
  let raf = null;
  let visible = false;
  let paused = false;

  const setBars = (i, ratio) => {
    tabs.forEach((tab, n) => {
      const fill = tab.querySelector(".bar i");
      if (!fill) return;
      fill.style.width = n < i ? "100%" : n === i ? `${Math.min(ratio, 1) * 100}%` : "0%";
    });
  };

  const play = (i) => {
    const video = videos[i];
    if (!video) return;
    video.muted = true;
    const attempt = video.play();
    if (attempt && typeof attempt.catch === "function") attempt.catch(() => {});
  };

  const show = (next) => {
    index = (next + slides.length) % slides.length;
    slides.forEach((slide, n) => slide.classList.toggle("is-active", n === index));
    tabs.forEach((tab, n) => {
      tab.classList.toggle("is-active", n === index);
      tab.setAttribute("aria-selected", String(n === index));
      tab.setAttribute("tabindex", n === index ? "0" : "-1");
    });
    videos.forEach((video, n) => {
      if (n === index) play(n);
      else video.pause();
    });
    elapsed = 0;
    setBars(index, 0);
  };

  const tick = (now) => {
    if (!last) last = now;
    const delta = now - last;
    last = now;
    if (!paused && visible) elapsed += delta;
    const limit = durations[index] || DURATION;
    if (elapsed >= limit) {
      show(index + 1);
    } else {
      setBars(index, elapsed / limit);
    }
    raf = requestAnimationFrame(tick);
  };

  if (reduceMotion) {
    show(0);
    setBars(0, 0);
  } else {
    show(0);
    raf = requestAnimationFrame(tick);

    const pause = () => { paused = true; };
    const resume = () => { paused = false; last = 0; };
    reel.addEventListener("focusin", pause);
    reel.addEventListener("focusout", resume);
    document.addEventListener("visibilitychange", () => {
      if (document.hidden) { paused = true; videos[index] && videos[index].pause(); }
      else { paused = false; last = 0; play(index); }
    });

    if ("IntersectionObserver" in window) {
      const seen = new IntersectionObserver(
        (entries) => {
          entries.forEach((entry) => {
            visible = entry.isIntersecting;
            if (visible) { last = 0; play(index); }
            else { videos[index] && videos[index].pause(); }
          });
        },
        { threshold: 0.25 }
      );
      seen.observe(reel);
    } else {
      visible = true;
    }
  }

  tabs.forEach((tab, n) => {
    tab.addEventListener("click", () => {
      show(n);
      last = 0;
    });
    tab.addEventListener("keydown", (event) => {
      if (event.key === "ArrowRight" || event.key === "ArrowDown") {
        event.preventDefault();
        show(index + 1);
        tabs[index].focus();
      }
      if (event.key === "ArrowLeft" || event.key === "ArrowUp") {
        event.preventDefault();
        show(index - 1);
        tabs[index].focus();
      }
    });
  });

  window.addEventListener("pagehide", () => {
    if (raf) cancelAnimationFrame(raf);
  });
})();

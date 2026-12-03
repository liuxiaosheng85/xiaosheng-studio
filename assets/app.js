(() => {
  const TITLES = {
    deskpilot: "智枢 DeskPilot · 晓笙同学技术开发团队",
    suixin: "随心笔记 FreeMind · 晓笙同学技术开发团队",
  };
  const DESCS = {
    deskpilot:
      "智枢 DeskPilot：百万级本地索引、AI 执行、知识库问答、四套主题。写操作先预览、确认后才执行，数据默认不出电脑。",
    suixin:
      "随心笔记 FreeMind：富文本笔记、双向链接、日历待办、人脉管理与本地 AI。五套主题、每日备份、零订阅。",
  };

  const views = Array.from(document.querySelectorAll(".product-view"));
  const tabs = Array.from(document.querySelectorAll(".ps-tab"));
  const meta = document.querySelector('meta[name="description"]');

  function pickFromHash() {
    const h = (location.hash || "").toLowerCase();
    if (h.includes("suixin")) return "suixin";
    return "deskpilot";
  }

  function setProduct(key, opts = {}) {
    if (!TITLES[key]) key = "deskpilot";
    views.forEach((view) => {
      view.hidden = view.dataset.view !== key;
    });
    tabs.forEach((tab) => {
      const on = tab.dataset.product === key;
      tab.classList.toggle("is-active", on);
      tab.setAttribute("aria-selected", on ? "true" : "false");
    });
    document.title = TITLES[key];
    if (meta) meta.setAttribute("content", DESCS[key]);
    if (opts.hash !== false) {
      history.replaceState(null, "", "#" + key);
    }
    if (opts.scroll) {
      window.scrollTo({ top: 0, behavior: "smooth" });
    }
    requestAnimationFrame(() => observeReveals());
  }

  tabs.forEach((tab) => {
    tab.addEventListener("click", () => setProduct(tab.dataset.product, { scroll: true }));
  });

  window.addEventListener("hashchange", () => {
    if (/^#(deskpilot|suixin|view-deskpilot|view-suixin)$/i.test(location.hash)) {
      setProduct(pickFromHash(), { hash: false, scroll: false });
    }
  });

  /* 导航滚动状态 */
  const nav = document.getElementById("nav");
  const onScroll = () => nav && nav.classList.toggle("scrolled", window.scrollY > 10);
  onScroll();
  window.addEventListener("scroll", onScroll, { passive: true });

  /* 进场动画 */
  const io = new IntersectionObserver(
    (entries) => {
      entries.forEach((entry) => {
        if (entry.isIntersecting) {
          entry.target.classList.add("in");
          io.unobserve(entry.target);
        }
      });
    },
    { threshold: 0.12, rootMargin: "0px 0px -6% 0px" }
  );

  function observeReveals() {
    document.querySelectorAll(".reveal:not(.in)").forEach((el) => io.observe(el));
  }

  /* 图片加载失败时不显示破图 */
  document.querySelectorAll("img").forEach((img) => {
    img.addEventListener("error", () => {
      img.style.opacity = "0.25";
      img.alt = (img.alt || "") + "（图片加载失败）";
    });
  });

  setProduct(pickFromHash(), { hash: false, scroll: false });
  observeReveals();
  if (/^#(deskpilot|suixin)$/i.test(location.hash)) {
    const toTop = () => window.scrollTo(0, 0);
    toTop();
    requestAnimationFrame(() => requestAnimationFrame(toTop));
    window.addEventListener("load", toTop, { once: true });
  }
})();

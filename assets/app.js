(() => {
  const nav = document.getElementById("nav");
  const setNav = () => nav.classList.toggle("scrolled", window.scrollY > 8);
  setNav();
  window.addEventListener("scroll", setNav, { passive: true });

  const reveals = document.querySelectorAll(".reveal");
  if ("IntersectionObserver" in window) {
    const io = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting) {
            entry.target.classList.add("in");
            io.unobserve(entry.target);
          }
        });
      },
      { threshold: 0.12, rootMargin: "0px 0px -40px 0px" }
    );
    reveals.forEach((el) => io.observe(el));
  } else {
    reveals.forEach((el) => el.classList.add("in"));
  }

  document.querySelectorAll("img").forEach((img) => {
    img.addEventListener("error", () => {
      img.style.minHeight = "120px";
      img.alt = "图片加载失败：" + img.getAttribute("src");
    });
  });
})();

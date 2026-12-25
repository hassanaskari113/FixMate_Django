// Navbar, menu and scroll reveal. Everything stays visible without JavaScript.
document.addEventListener("DOMContentLoaded", function () {
  const nav = document.querySelector(".navbar");
  if (nav) {
    addEventListener("scroll", () => nav.classList.toggle("scrolled", scrollY > 40), { passive: true });
    const btn = nav.querySelector(".menu");
    const setMenu = open => {
      nav.classList.toggle("open", open);
      document.body.classList.toggle("menu-open", open);
      btn.setAttribute("aria-expanded", open);
      btn.setAttribute("aria-label", open ? "Close menu" : "Open menu");
    };
    const closeDrops = () => nav.querySelectorAll("details[open]").forEach(d => d.open = false);
    btn.addEventListener("click", () => setMenu(!nav.classList.contains("open")));
    addEventListener("click", e => {
      if (!nav.contains(e.target)) { setMenu(false); closeDrops(); }
      else if (!e.target.closest("details")) closeDrops();
      if (e.target.closest(".nav-panel a")) setMenu(false);
    });
    addEventListener("keydown", e => { if (e.key === "Escape") { setMenu(false); closeDrops(); } });
    // Back to desktop width: reset the mobile menu
    matchMedia("(min-width: 1101px)").addEventListener("change", () => { setMenu(false); closeDrops(); });
  }
  // Column names for tables that turn into cards on phones
  document.querySelectorAll(".table-wrap table").forEach(t => {
    const heads = [...t.querySelectorAll("thead th")].map(th => th.textContent.trim());
    t.querySelectorAll("tbody tr").forEach(tr => [...tr.children].forEach((td, i) => td.dataset.label = heads[i] || ""));
    t.classList.add("stack");
  });
  if (matchMedia("(prefers-reduced-motion: reduce)").matches || !("IntersectionObserver" in window)) return;
  const seen = new IntersectionObserver(list => list.forEach(e => {
    if (e.isIntersecting) { e.target.classList.add("in"); seen.unobserve(e.target); }
  }), { threshold: 0.05 });
  document.querySelectorAll(".lp h2, .lead, .split > *, .lp-cards article, .alt > *, .process li, .dash .card, .table-wrap").forEach(el => {
    el.classList.add("reveal"); seen.observe(el);
  });
});
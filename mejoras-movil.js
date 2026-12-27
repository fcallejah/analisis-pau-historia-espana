(() => {
  const button = document.createElement("button");
  button.type = "button";
  button.className = "back-up";
  button.textContent = "↑ Arriba";
  button.setAttribute("aria-label", "Volver al principio");
  button.hidden = true;
  document.body.append(button);
  const paint = () => { button.hidden = window.scrollY < window.innerHeight * 2; };
  window.addEventListener("scroll", paint, { passive: true });
  button.addEventListener("click", () => {
    const calm = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    window.scrollTo({ top: 0, behavior: calm ? "auto" : "smooth" });
  });
  paint();

  const search = document.querySelector("#document-search");
  if (!search) return;
  const full = search.placeholder;
  const narrow = window.matchMedia("(max-width: 620px)");
  const fit = () => { search.placeholder = narrow.matches ? "Buscar…" : full; };
  narrow.addEventListener("change", fit);
  fit();
})();

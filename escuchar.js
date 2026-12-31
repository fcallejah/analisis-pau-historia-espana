// Botón «Escuchar» de los apuntes: lista de episodios, voz, reproductor fijo y suscripción al pódcast.
(() => {
  "use strict";
  const datos = window.PAU_AUDIOS;
  const bloque = Number(document.querySelector(".reading-number")?.textContent);
  const herramientas = document.querySelector(".print-tools");
  const eps = datos?.episodios.filter((e) => e.b === bloque);
  if (!eps?.length || !herramientas) return;

  const lee = (k, d) => { try { return JSON.parse(localStorage.getItem(k)) ?? d; } catch { return d; } };
  const guarda = (k, v) => { try { localStorage.setItem(k, JSON.stringify(v)); } catch { /* sin almacenamiento */ } };
  const VOZ = { m: ["femenina", "mujer"], h: ["masculina", "hombre"] };
  const VELOCIDADES = [1, 1.25, 1.5, 1.75, 0.8];
  let voz = lee("pau-he.voz", "m") === "h" ? "h" : "m";
  let velocidad = VELOCIDADES.includes(lee("pau-he.velocidad", 1)) ? lee("pau-he.velocidad", 1) : 1;
  const sitios = lee("pau-he.escuchado", {});
  let actual = null, destino = null, apuntado = 0, arrastra = false;

  const svg = (d, trazo) => `<svg viewBox="0 0 24 24" aria-hidden="true" ${trazo ? 'fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"' : 'fill="currentColor"'}>${d}</svg>`;
  const PLAY = svg('<path d="M8 5.2v13.6L19 12z"/>'), PAUSA = svg('<path d="M7 5h4v14H7zM13 5h4v14h-4z"/>');
  const CASCO = svg('<path d="M4 14v-2a8 8 0 0 1 16 0v2"/><rect x="3" y="14" width="5" height="7" rx="2"/><rect x="16" y="14" width="5" height="7" rx="2"/>', 1);
  const BAJA = svg('<path d="M12 4v11m-4-4 4 4 4-4M5 20h14"/>', 1);
  const reloj = (s) => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, "0")}`;
  const minutos = (s) => `${Math.max(1, Math.round(s / 60))} min`;
  const archivo = (e) => new URL(`${datos.base}${e.f}-${VOZ[voz][1]}.mp3`, document.baseURI).href;
  const canal = () => `${datos.base}podcast-${VOZ[voz][1]}.xml`;
  const portada = () => new URL(`../assets/podcast/portada-${VOZ[voz][1]}.jpg`, document.baseURI).href;
  const crea = (html) => { const t = document.createElement("template"); t.innerHTML = html.trim(); return t.content.firstElementChild; };

  const boton = crea(`<button type="button" class="oir-boton" aria-expanded="false" aria-controls="oir-panel">${CASCO}Escuchar</button>`);
  herramientas.prepend(boton);
  const panel = crea(`<section class="oir-panel" id="oir-panel" aria-labelledby="oir-titulo" hidden>
    <div class="oir-cab"><img alt="" width="84" height="84"><div><h2 id="oir-titulo">Escuchar el bloque&nbsp;${bloque}</h2><p></p></div></div>
    <div class="oir-voz" role="group" aria-label="Voz"><button type="button" data-voz="h">Voz masculina</button><button type="button" data-voz="m">Voz femenina</button></div>
    <ul class="oir-lista">${eps.map((e, i) => `<li data-i="${i}"><button type="button" class="oir-play"></button><div><b>${e.n} · ${e.t}</b><small></small></div><a class="oir-baja">${BAJA}</a></li>`).join("")}</ul>
    <div class="oir-pie"><span>También en tu app de pódcast</span><button type="button" aria-expanded="false" aria-controls="oir-apps">Suscribirme</button></div>
    <div class="oir-apps" id="oir-apps" hidden><p>Elige tu app. Te suscribes a la voz que tengas marcada, y los episodios nuevos te llegan solos.</p>
      <div><a data-app="apple">Apple Podcasts<small>iPhone</small></a><a data-app="antenna" target="_blank" rel="noopener noreferrer">AntennaPod<small>Android</small></a><a data-app="pocket">Pocket Casts<small>los dos</small></a><button type="button" data-copia>Copiar enlace</button></div></div>
    <p class="oir-aviso" role="status">Voz sintética. Música: Manuel de Falla, <cite>La vida breve</cite>.</p></section>`);
  herramientas.closest(".reading-title")?.after(panel);
  if (!panel.isConnected) herramientas.after(panel);
  const barra = crea(`<div class="oir-barra" role="region" aria-label="Reproductor" hidden>
    <button type="button" class="oir-cierra" aria-label="Cerrar el reproductor">×</button>
    <div class="oir-fila"><p><span></span><small></small></p><button type="button" data-salto="-15" aria-label="Retroceder 15 segundos">−15</button><button type="button" class="oir-pausa"></button><button type="button" data-salto="15" aria-label="Avanzar 15 segundos">+15</button><button type="button" class="oir-vel"></button></div>
    <input type="range" min="0" max="100" value="0" step="1" aria-label="Posición del audio"></div>`);
  document.body.append(barra);
  const audio = new Audio(); audio.preload = "none";
  const $ = (s, r = panel) => r.querySelector(s);
  const aviso = $(".oir-aviso"), textoAviso = aviso.innerHTML, barraTitulo = $("p span", barra), barraTiempo = $("p small", barra), pausa = $(".oir-pausa", barra), linea = $("input", barra), vel = $(".oir-vel", barra);

  // Un botón debajo del título de cada apartado
  const chips = [];
  eps.forEach((e) => e.s.forEach((s, i) => {
    const resumen = !s.id, titulo = resumen ? document.querySelector(`[data-recuerda="${e.f}"]`) : document.getElementById(s.id);
    if (!titulo) return;
    const chip = crea(`<button type="button" class="oir-chip"></button>`);
    chip.addEventListener("click", () => (chip.dataset.suena !== undefined ? alterna() : pon(e, i ? s[voz] : 0)));
    titulo.after(chip); chips.push({ chip, e, i, titulo, resumen });
  }));
  // Otros guiones añaden preguntas bajo el título: el botón vuelve a pegarse a él
  const junto = () => chips.forEach(({ chip, titulo }) => { if (titulo.nextElementSibling !== chip) titulo.after(chip); });
  if (chips.length) new MutationObserver(junto).observe(chips[0].titulo.closest(".reading-content"), { childList: true, subtree: true });
  const tramo = (e, i) => (e.s[i + 1]?.[voz] ?? e[voz]) - (i ? e.s[i][voz] : 0);
  const segundo = () => (destino ?? audio.currentTime) || 0;
  const apartado = (e, t) => { let k = 0; e.s.forEach((s, i) => { if (i && t >= s[voz] - 0.5) k = i; }); return k; };

  function pinta() {
    const suena = actual && !audio.paused;
    $("img").src = portada();
    $(".oir-cab p").textContent = `${eps.length} ${eps.length > 1 ? "episodios" : "episodio"} · ${Math.round(eps.reduce((a, e) => a + e[voz], 0) / 60)} minutos`;
    panel.querySelectorAll("[data-voz]").forEach((b) => b.setAttribute("aria-pressed", b.dataset.voz === voz));
    panel.querySelectorAll("li").forEach((li) => {
      const e = eps[li.dataset.i], este = e === actual, t = este ? segundo() : sitios[e.f] || 0;
      li.toggleAttribute("data-suena", este);
      const p = $(".oir-play", li); p.innerHTML = este && suena ? PAUSA : PLAY;
      p.setAttribute("aria-label", `${este && suena ? "Pausar" : "Escuchar"} ${e.n}, ${e.t}`);
      $("small", li).textContent = minutos(e[voz]) + (este && suena ? " · sonando" : t > 5 ? ` · vas por ${reloj(t)}` : "");
      const a = $("a", li); a.href = archivo(e); a.download = `${e.n} ${e.t} - voz ${VOZ[voz][0]}.mp3`; a.setAttribute("aria-label", `Descargar ${e.n}, ${e.t}`);
    });
    const k = actual ? apartado(actual, segundo()) : -1;
    chips.forEach(({ chip, e, i, resumen }) => {
      const este = e === actual && i === k; chip.toggleAttribute("data-suena", este);
      const texto = este ? (suena ? "Pausar" : "Seguir escuchando") : `Escuchar este ${resumen ? "resumen" : "apartado"} · ${minutos(tramo(e, i))}`;
      if (chip.dataset.texto !== texto) { chip.dataset.texto = texto; chip.innerHTML = `${este && suena ? PAUSA : este ? PLAY : CASCO}<span>${texto}</span>`; }
    });
    $('[data-app="apple"]').href = canal().replace("https:", "podcast:");
    $('[data-app="pocket"]').href = canal().replace("https://", "pktc://subscribe/");
    $('[data-app="antenna"]').href = `https://antennapod.org/deeplink/subscribe?url=${encodeURIComponent(canal())}&title=${encodeURIComponent("PÁUgina")}`;
    pausa.innerHTML = suena ? PAUSA : PLAY; pausa.setAttribute("aria-label", suena ? "Pausar" : "Reproducir");
    vel.textContent = `${String(velocidad).replace(".", ",")}×`; vel.setAttribute("aria-label", `Velocidad ${velocidad}. Cambiar`);
    avanza();
  }
  function avanza() {
    if (!actual) return;
    const t = segundo(), total = actual[voz];
    barraTitulo.textContent = `${actual.n} · ${actual.t}`;
    barraTiempo.textContent = `${reloj(arrastra ? Number(linea.value) : t)} de ${reloj(total)}`;
    linea.max = Math.floor(total); if (!arrastra) linea.value = Math.floor(t);
    linea.setAttribute("aria-valuetext", `${reloj(t)} de ${reloj(total)}`);
  }
  function anota(e, t) {
    if (!e) return;
    if (t > 5 && t < e[voz] - 15) sitios[e.f] = Math.floor(t); else delete sitios[e.f];
    guarda("pau-he.escuchado", sitios);
  }
  function pon(e, t, suena = true) {
    if (actual && actual !== e) anota(actual, segundo());
    const url = archivo(e);
    actual = e; barra.hidden = false; document.body.classList.add("oir-sonando"); aviso.innerHTML = textoAviso;
    if (audio.src !== url) { destino = t; audio.src = url; if (!suena) audio.preload = "metadata"; }
    else if (audio.readyState) audio.currentTime = t; else destino = t;
    audio.defaultPlaybackRate = audio.playbackRate = velocidad;
    if (suena) audio.play().catch(() => pinta());
    if ("mediaSession" in navigator) {
      navigator.mediaSession.metadata = new MediaMetadata({ title: `${e.n} ${e.t}`, artist: `PÁUgina · Voz ${VOZ[voz][0]}`, album: `Historia de España · Bloque ${bloque}`, artwork: [{ src: portada(), sizes: "320x320", type: "image/jpeg" }] });
    }
    pinta();
  }
  function alterna() { if (audio.paused) audio.play().catch(() => pinta()); else audio.pause(); }
  function salta(s) { if (actual) { const t = Math.min(actual[voz] - 1, Math.max(0, segundo() + s)); if (audio.readyState) audio.currentTime = t; else destino = t; avanza(); } }
  // El mismo punto del texto en la otra voz: se busca dentro del apartado que suena
  function traduce(e, t, de, a) {
    const pd = [0, ...e.s.map((s) => s[de]), e[de]], pa = [0, ...e.s.map((s) => s[a]), e[a]];
    const i = Math.max(0, pd.findLastIndex ? pd.findLastIndex((x) => x <= t) : pd.filter((x) => x <= t).length - 1);
    if (i >= pd.length - 1) return pa.at(-1);
    return pa[i] + (t - pd[i]) / (pd[i + 1] - pd[i]) * (pa[i + 1] - pa[i]);
  }

  boton.addEventListener("click", () => {
    panel.hidden = !panel.hidden; boton.setAttribute("aria-expanded", !panel.hidden);
    if (!panel.hidden) panel.scrollIntoView({ block: "nearest", behavior: matchMedia("(prefers-reduced-motion:reduce)").matches ? "auto" : "smooth" });
  });
  panel.addEventListener("click", async (ev) => {
    const b = ev.target.closest("button"); if (!b) return;
    if (b.dataset.voz && b.dataset.voz !== voz) {
      const antes = voz, t = segundo(), sonaba = actual && !audio.paused; voz = b.dataset.voz; guarda("pau-he.voz", voz);
      for (const e of eps) if (sitios[e.f]) sitios[e.f] = Math.floor(traduce(e, sitios[e.f], antes, voz));
      guarda("pau-he.escuchado", sitios);
      if (actual) pon(actual, traduce(actual, t, antes, voz), sonaba); else pinta();
    } else if (b.classList.contains("oir-play")) {
      const e = eps[b.closest("li").dataset.i]; if (e === actual) alterna(); else pon(e, sitios[e.f] || 0);
    } else if (b.closest(".oir-pie")) {
      const apps = $(".oir-apps"); apps.hidden = !apps.hidden; b.setAttribute("aria-expanded", !apps.hidden);
    } else if (b.dataset.copia !== undefined) {
      try { await navigator.clipboard.writeText(canal()); b.textContent = "Enlace copiado"; } catch { b.textContent = "No se ha podido copiar"; }
      setTimeout(() => { b.textContent = "Copiar enlace"; }, 2500);
    }
  });
  barra.addEventListener("click", (ev) => {
    const b = ev.target.closest("button"); if (!b) return;
    if (b.dataset.salto) salta(Number(b.dataset.salto));
    else if (b === pausa) alterna();
    else if (b === vel) { velocidad = VELOCIDADES[(VELOCIDADES.indexOf(velocidad) + 1) % VELOCIDADES.length]; guarda("pau-he.velocidad", velocidad); audio.defaultPlaybackRate = audio.playbackRate = velocidad; pinta(); }
    else { audio.pause(); anota(actual, segundo()); actual = null; barra.hidden = true; document.body.classList.remove("oir-sonando"); pinta(); boton.focus({ preventScroll: true }); }
  });
  linea.addEventListener("input", () => { arrastra = true; avanza(); });
  linea.addEventListener("change", () => { arrastra = false; const t = Number(linea.value); if (audio.readyState) audio.currentTime = t; else destino = t; avanza(); });

  audio.addEventListener("loadedmetadata", () => { if (destino !== null) { audio.currentTime = destino; destino = null; } audio.playbackRate = velocidad; });
  audio.addEventListener("play", pinta);
  audio.addEventListener("pause", () => { if (actual) anota(actual, segundo()); pinta(); });
  let ultimo = -1;
  audio.addEventListener("timeupdate", () => {
    if (!actual) return;
    avanza();
    const k = apartado(actual, segundo()); if (k !== ultimo) { ultimo = k; pinta(); }
    if (Date.now() - apuntado > 5000) { apuntado = Date.now(); anota(actual, segundo()); }
  });
  audio.addEventListener("ended", () => { const e = actual; if (!e) return; delete sitios[e.f]; guarda("pau-he.escuchado", sitios); const sig = eps[eps.indexOf(e) + 1]; if (sig) pon(sig, 0); else pinta(); });
  audio.addEventListener("error", () => { if (!actual) return; aviso.textContent = "No se ha podido cargar el audio. Comprueba la conexión y vuelve a intentarlo."; barraTiempo.textContent = "No se ha podido cargar. Comprueba la conexión."; audio.removeAttribute("src"); actual = null; pausa.innerHTML = PLAY; });
  addEventListener("pagehide", () => { if (actual) anota(actual, segundo()); });
  if ("mediaSession" in navigator) {
    const ms = navigator.mediaSession, otro = (d) => () => { const e = eps[eps.indexOf(actual) + d]; if (e) pon(e, 0); };
    for (const [k, f] of [["play", () => audio.play()], ["pause", () => audio.pause()], ["seekbackward", () => salta(-15)], ["seekforward", () => salta(15)], ["previoustrack", otro(-1)], ["nexttrack", otro(1)], ["seekto", (d) => { audio.currentTime = d.seekTime; }]]) { try { ms.setActionHandler(k, f); } catch { /* no disponible */ } }
  }
  pinta();
})();

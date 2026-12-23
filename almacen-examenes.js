(() => {
  const carousel = document.querySelector(".archive-quick-carousel");
  if (carousel) {
    const track = carousel.querySelector(".archive-quick-links");
    const controls = carousel.querySelector(".archive-quick-controls");
    const dots = carousel.querySelector(".archive-quick-dots");
    const originals = [...track.querySelectorAll(".archive-quick-link")];
    const interval = 6500;
    const mobile = window.matchMedia("(max-width: 760px)");
    const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)");
    let active = 0;
    let paused = false;
    let hovered = false;
    let focused = false;
    let touching = false;
    let visible = true;
    let normalizing = false;
    let settleTimer;
    let autoTimer;
    let progressFrame;
    let remaining = interval;
    let startedAt = null;
    let drag = null;
    let suppressClick = false;

    const copyCard = (card) => {
      const copy = card.cloneNode(true);
      copy.setAttribute("aria-hidden", "true");
      copy.inert = true;
      return copy;
    };
    const firstCopy = copyCard(originals[0]);
    const lastCopy = copyCard(originals[originals.length - 1]);
    track.insertBefore(lastCopy, originals[0]);
    track.append(firstCopy);
    const cards = [...track.children];
    const cardLeft = (card) => card.getBoundingClientRect().left
      - track.getBoundingClientRect().left + track.scrollLeft - track.clientLeft;
    const nearestCard = () => {
      const center = track.scrollLeft + track.clientWidth / 2;
      return cards.reduce((nearest, card, index) => {
        const distance = Math.abs(cardLeft(card) + card.clientWidth / 2 - center);
        return distance < nearest.distance ? { index, distance } : nearest;
      }, { index: 0, distance: Infinity }).index;
    };
    const logicalIndex = (index) => index === 0 ? originals.length - 1
      : index === cards.length - 1 ? 0 : index - 1;
    const syncDots = (index) => {
      const next = logicalIndex(index);
      const changed = next !== active;
      active = next;
      [...dots.children].forEach((dot, dotIndex) => {
        if (dotIndex === active) dot.setAttribute("aria-current", "true");
        else dot.removeAttribute("aria-current");
      });
      if (changed) scheduleAutoAdvance(true);
    };
    originals.forEach((card, index) => {
      const dot = document.createElement("button");
      dot.type = "button";
      dot.className = "note-dot archive-quick-dot";
      const bar = document.createElement("span");
      bar.setAttribute("aria-hidden", "true");
      dot.append(bar);
      if (index === 0) dot.setAttribute("aria-current", "true");
      dot.addEventListener("click", () => {
        if (index !== active) goTo(index);
        else if (!reduceMotion.matches) {
          paused = !paused;
          scheduleAutoAdvance();
        }
      });
      dots.append(dot);
    });

    function updateProgress() {
      const timeLeft = startedAt === null
        ? remaining : Math.max(0, remaining - (performance.now() - startedAt));
      dots.style.setProperty("--archive-progress", String(1 - timeLeft / interval));
      if (startedAt !== null) progressFrame = requestAnimationFrame(updateProgress);
    }

    function scheduleAutoAdvance(reset = false) {
      if (startedAt !== null) {
        remaining = Math.max(0, remaining - (performance.now() - startedAt));
        startedAt = null;
      }
      clearTimeout(autoTimer);
      cancelAnimationFrame(progressFrame);
      if (reset) remaining = interval;
      const shouldPause = paused || hovered || focused || touching || drag !== null || !visible || document.hidden
        || reduceMotion.matches || !mobile.matches;
      controls.dataset.paused = String(shouldPause);
      [...dots.children].forEach((dot, index) => {
        const name = originals[index].querySelector("strong").textContent;
        const label = index !== active ? `Ir a ${name}`
          : reduceMotion.matches ? `${name}, recurso actual; movimiento reducido activado`
          : `${name}, recurso actual. ${paused ? "Reanudar" : "Pausar"} rotación`;
        dot.setAttribute("aria-label", label);
        dot.title = label;
      });
      if (!shouldPause) {
        startedAt = performance.now();
        autoTimer = setTimeout(() => {
          startedAt = null;
          remaining = interval;
          move(1);
        }, remaining);
      }
      updateProgress();
    }

    function scrollToCard(card, behavior) {
      track.scrollTo({ left: cardLeft(card), behavior });
    }

    function goTo(index) {
      scrollToCard(originals[index], reduceMotion.matches ? "instant" : "smooth");
      scheduleAutoAdvance(true);
    }

    function move(direction) {
      const current = logicalIndex(nearestCard());
      const target = current + direction;
      const card = target < 0 ? lastCopy
        : target >= originals.length ? firstCopy : originals[target];
      scrollToCard(card, reduceMotion.matches ? "instant" : "smooth");
      scheduleAutoAdvance();
    }

    function settle() {
      clearTimeout(settleTimer);
      if (normalizing || drag?.moved) return;
      const index = nearestCard();
      track.classList.remove("is-settling");
      if (index === 0 || index === cards.length - 1) {
        normalizing = true;
        track.classList.add("is-looping");
        const target = index === 0 ? originals[originals.length - 1] : originals[0];
        scrollToCard(target, "instant");
        syncDots(index);
        requestAnimationFrame(() => {
          track.classList.remove("is-looping");
          normalizing = false;
          scheduleAutoAdvance();
        });
      } else {
        syncDots(index);
        scheduleAutoAdvance();
      }
    }

    track.addEventListener("scroll", () => {
      if (normalizing) return;
      syncDots(nearestCard());
      clearTimeout(settleTimer);
      settleTimer = setTimeout(settle, 140);
    }, { passive: true });
    track.addEventListener("scrollend", settle);
    track.addEventListener("touchstart", () => {
      touching = true;
      scheduleAutoAdvance();
    }, { passive: true });
    const endTouch = (event) => {
      touching = event.touches.length > 0;
      scheduleAutoAdvance(!touching);
    };
    track.addEventListener("touchend", endTouch, { passive: true });
    track.addEventListener("touchcancel", endTouch, { passive: true });
    track.addEventListener("pointerdown", (event) => {
      if (!mobile.matches || event.pointerType !== "mouse" || event.button !== 0) return;
      suppressClick = false;
      drag = { id: event.pointerId, x: event.clientX, left: track.scrollLeft, moved: false };
      scheduleAutoAdvance();
    });
    track.addEventListener("pointermove", (event) => {
      if (!drag || event.pointerId !== drag.id) return;
      const delta = event.clientX - drag.x;
      if (!drag.moved && Math.abs(delta) < 6) return;
      if (!drag.moved) {
        drag.moved = true;
        track.classList.add("is-dragging");
        track.setPointerCapture(event.pointerId);
      }
      event.preventDefault();
      track.scrollLeft = drag.left - delta;
    });
    const endDrag = (event) => {
      if (!drag || event.pointerId !== drag.id) return;
      const moved = drag.moved;
      drag = null;
      if (moved) track.classList.add("is-settling");
      track.classList.remove("is-dragging");
      if (track.hasPointerCapture(event.pointerId)) track.releasePointerCapture(event.pointerId);
      if (moved) {
        suppressClick = true;
        scrollToCard(cards[nearestCard()], reduceMotion.matches ? "instant" : "smooth");
        clearTimeout(settleTimer);
        settleTimer = setTimeout(settle, 160);
      }
      scheduleAutoAdvance(moved);
    };
    track.addEventListener("pointerup", endDrag);
    track.addEventListener("pointercancel", endDrag);
    track.addEventListener("lostpointercapture", endDrag);
    track.addEventListener("pointerleave", (event) => {
      if (drag && !drag.moved) endDrag(event);
    });
    track.addEventListener("dragstart", (event) => {
      if (mobile.matches) event.preventDefault();
    });
    track.addEventListener("click", (event) => {
      if (!suppressClick || event.detail === 0) return;
      event.preventDefault();
      event.stopImmediatePropagation();
      suppressClick = false;
    }, true);
    carousel.addEventListener("pointerenter", (event) => {
      if (event.pointerType !== "mouse") return;
      hovered = true;
      scheduleAutoAdvance();
    });
    carousel.addEventListener("pointerleave", (event) => {
      if (event.pointerType !== "mouse") return;
      hovered = false;
      scheduleAutoAdvance(true);
    });
    carousel.addEventListener("focusin", () => {
      focused = true;
      scheduleAutoAdvance();
    });
    carousel.addEventListener("focusout", () => {
      queueMicrotask(() => {
        focused = carousel.contains(document.activeElement);
        scheduleAutoAdvance(!focused);
      });
    });
    document.addEventListener("visibilitychange", scheduleAutoAdvance);
    mobile.addEventListener("change", () => {
      scrollToCard(mobile.matches ? originals[0] : cards[1], "instant");
      scheduleAutoAdvance();
    });
    reduceMotion.addEventListener("change", scheduleAutoAdvance);
    if ("IntersectionObserver" in window) {
      new IntersectionObserver(([entry]) => {
        visible = entry.isIntersecting;
        scheduleAutoAdvance();
      }).observe(carousel);
    }
    if (mobile.matches) {
      normalizing = true;
      track.classList.add("is-looping");
      scrollToCard(originals[0], "instant");
      requestAnimationFrame(() => {
        scrollToCard(originals[0], "instant");
        requestAnimationFrame(() => {
          track.classList.remove("is-looping");
          normalizing = false;
          scheduleAutoAdvance();
        });
      });
    }
    scheduleAutoAdvance();
  }

  const container = document.getElementById("archive-container");
  fetch("index.html").then((response) => {
    if (!response.ok) throw new Error(`Error ${response.status}`);
    return response.text();
  }).then((html) => {
    const archive = new DOMParser().parseFromString(html, "text/html").getElementById("archivo-orientaciones");
    if (!archive) throw new Error("No se encontró el almacén.");
    const heading = archive.querySelector("#archivo-orientaciones-title");
    const title = document.createElement("h1");
    title.id = heading.id;
    title.className = heading.className;
    title.replaceChildren(...heading.childNodes);
    heading.replaceWith(title);
    container.replaceChildren(archive);
    initArchive();
  }).catch((error) => {
    container.textContent = `No se pudo cargar el almacén (${error.message}). `;
    const link = document.createElement("a");
    link.href = "index.html#archivo-orientaciones";
    link.textContent = "Abrirlo en la página principal";
    container.append(link);
  });
  if ("serviceWorker" in navigator && window.isSecureContext) {
    navigator.serviceWorker.register("sw.js").catch((error) => {
      console.error("No se pudo registrar el servicio sin conexión:", error);
    });
  }
})();

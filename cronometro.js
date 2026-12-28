// Cuenta atrás del simulacro: de 1 a 90 minutos, siempre a mano. Guarda la hora de fin para no perderla al recargar.
(() => {
  const box = document.getElementById("exam-timer");
  if (!box) return;
  const input = document.getElementById("exam-timer-minutes");
  const clock = document.getElementById("exam-timer-clock");
  const toggle = document.getElementById("exam-timer-toggle");
  const reset = document.getElementById("exam-timer-reset");
  const notice = document.getElementById("exam-timer-notice");
  const key = "pau-he-exam-timer-v1";
  const MIN = 1, MAX = 90;
  let state = { minutes: 90, left: null, end: null }; // left: ms en pausa; end: hora de fin en marcha
  let tick = 0, audio = null;

  const clamp = (value) => Math.min(MAX, Math.max(MIN, Math.round(Number(value)) || MAX));
  const save = () => { try { localStorage.setItem(key, JSON.stringify(state)); } catch (e) { /* sin almacenamiento */ } };
  const remaining = () => state.end !== null ? Math.max(0, state.end - Date.now()) : state.left ?? state.minutes * 60000;

  function render() {
    const seconds = Math.ceil(remaining() / 1000);
    const running = state.end !== null;
    const finished = seconds === 0;
    const started = running || state.left !== null;
    clock.textContent = `${String(Math.floor(seconds / 60)).padStart(2, "0")}:${String(seconds % 60).padStart(2, "0")}`;
    toggle.textContent = running ? "Pausar" : started ? "Continuar" : "Empezar";
    toggle.disabled = finished;
    input.disabled = started;
    reset.hidden = !started;
    box.classList.toggle("is-running", running);
    box.classList.toggle("is-last", started && !finished && seconds <= 300);
    box.classList.toggle("is-finished", finished);
  }

  function beep() {
    if (!audio) return;
    [0, 0.35, 0.7].forEach((delay) => {
      const tone = audio.createOscillator(), volume = audio.createGain();
      tone.frequency.value = 880;
      volume.gain.value = 0.15;
      tone.connect(volume).connect(audio.destination);
      tone.start(audio.currentTime + delay);
      tone.stop(audio.currentTime + delay + 0.2);
    });
  }

  function finish() {
    clearInterval(tick);
    state.end = null;
    state.left = 0;
    save();
    notice.textContent = "Tiempo terminado.";
    beep();
    render();
  }

  function update() {
    if (state.end !== null && remaining() === 0) finish();
    else render();
  }

  function run() {
    clearInterval(tick);
    tick = setInterval(update, 250);
  }

  toggle.addEventListener("click", () => {
    notice.textContent = "";
    if (state.end !== null) {
      state.left = remaining();
      state.end = null;
      clearInterval(tick);
    } else {
      if (state.left === null) state.minutes = clamp(input.value);
      input.value = state.minutes;
      state.end = Date.now() + remaining();
      state.left = null;
      try { audio ??= new AudioContext(); audio.resume(); } catch (e) { audio = null; }
      run();
    }
    save();
    render();
  });

  reset.addEventListener("click", () => {
    clearInterval(tick);
    state = { minutes: state.minutes, left: null, end: null };
    notice.textContent = "";
    save();
    render();
  });

  input.addEventListener("input", () => {
    const value = Number(input.value);
    if (Number.isInteger(value) && value >= MIN && value <= MAX) { state.minutes = value; save(); render(); }
  });
  input.addEventListener("change", () => { state.minutes = clamp(input.value); input.value = state.minutes; save(); render(); });
  document.addEventListener("visibilitychange", () => { if (!document.hidden) update(); });

  try {
    const saved = JSON.parse(localStorage.getItem(key));
    if (saved && saved.minutes >= MIN && saved.minutes <= MAX) {
      const valid = (value) => Number.isFinite(value) && value >= 0;
      state = { minutes: clamp(saved.minutes), left: valid(saved.left) ? Math.min(saved.left, MAX * 60000) : null, end: valid(saved.end) ? Math.min(saved.end, Date.now() + MAX * 60000) : null };
    }
  } catch (e) { /* estado no disponible */ }
  input.value = state.minutes;
  if (state.end !== null) run();
  update();
})();

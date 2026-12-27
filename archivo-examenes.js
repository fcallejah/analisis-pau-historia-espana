function initArchive() {
  const archive = document.getElementById("archivo-orientaciones");
  if (!archive) return;
  const dialog = document.getElementById("archive-dialog");
  const title = document.getElementById("archive-dialog-title");
  const content = dialog.querySelector(".archive-dialog-content");
  const left = dialog.querySelector(".archive-left");
  const right = dialog.querySelector(".archive-right");
  const coverage = archive.querySelector(".archive-coverage");
  const courses = [archive.querySelector(".orientation-current"), ...archive.querySelectorAll(".orientation-courses > li > *")];
  const orientations = new Map();
  let documentsPromise;
  let openSequence = 0;
  let currentYear;
  let touchStart;

  function loadDocuments() {
    if (!documentsPromise) {
      documentsPromise = fetch("data/documentos.json").then((response) => {
        if (!response.ok) throw new Error(`Error ${response.status}`);
        return response.json();
      }).then((data) => {
        if (!Array.isArray(data.documents)) throw new Error("El banco de documentos no tiene el formato esperado.");
        updateCourseStatuses(data.documents);
        return data.documents;
      }).catch((error) => {
        documentsPromise = null;
        throw error;
      });
    }
    return documentsPromise;
  }

  function addHeading(text) {
    const heading = document.createElement("h4");
    heading.textContent = text;
    content.append(heading);
  }

  function addList(items) {
    const list = document.createElement("ul");
    items.forEach(({ label, url }) => {
      const item = document.createElement("li");
      const element = document.createElement(url ? "a" : "span");
      element.textContent = label;
      if (url) {
        element.href = url;
        element.target = "_blank";
        element.rel = "noopener noreferrer";
      }
      item.append(element);
      list.append(item);
    });
    content.append(list);
  }

  function addNote(text) {
    const note = document.createElement("p");
    note.textContent = text;
    content.append(note);
  }

  function addLogseArchiveNote(year, placeholderCount) {
    const note = document.createElement("p");
    note.append("El paso del COU (Historia del Mundo Contemporáneo) a la LOGSE (Historia de España) fue gradual, entre 1993–94 y 2000–01. Este almacén reconstruye solo los modelos LOGSE andaluces.");
    if (year <= 1999 && placeholderCount > 0) {
      const count = placeholderCount === 6 ? "seis" : placeholderCount === 5 ? "cinco" : placeholderCount;
      note.append(` Los ${count} huecos son orientativos.`);
    }
    if (year < 1996) {
      note.append(" En 1995–96 se unificaron las pruebas de acceso a la universidad en Andalucía. Fuente: ");
      const link = document.createElement("a");
      link.href = "https://dialnet.unirioja.es/servlet/articulo?codigo=234674";
      link.target = "_blank";
      link.rel = "noopener noreferrer";
      link.textContent = "Las pruebas de Geología en la selectividad de Andalucía antes y después del distrito único";
      note.append(link, ".");
    }
    content.append(note);
  }

  function examOrder(label) {
    if (/\breserva\b/i.test(label)) return 1;
    if (/^titular\b/i.test(label)) return 0;
    if (/^suplente\b/i.test(label)) return 2;
    if (/^modelo orientaciones\b/i.test(label)) return 4;
    return 3;
  }

  function sessionOrder(label) {
    if (/\bordinaria\b/i.test(label)) return 0;
    if (/\bextraordinaria\b/i.test(label)) return 1;
    return 2;
  }

  function getExams(documents, year) {
    const exams = new Map();
    if (year === 1996) {
      exams.set("https://drive.google.com/file/d/1LD_rqdIKvrJcGrW-OLUyFciTSTuIDAGi/view", "Titular ordinaria");
    }
    if (year === 2000) {
      exams.set("https://drive.google.com/file/d/1b27-cU4BjM-vtIeIV7t580joxLrYZ_Ss/view?usp=drive_link", "Titular ordinaria");
    }
    if (year === 2018) {
      exams.set("https://drive.google.com/file/d/1KPYRW_-LdPXI1OHrup0p1hfQ8RO5IrsL/view", "Suplente ordinaria · reconstruido");
    }
    if (year >= 2017 && year <= 2026) {
      for (const [reference, id] of shortExamDriveIds) {
        if (!reference.startsWith(`${year} · `) || reference.endsWith("· Modelo PAU")) continue;
        exams.set(`https://drive.google.com/file/d/${id}/view`, reference.slice(7));
      }
    }
    for (const record of documents) {
      for (const appearance of record.appearances || []) {
        if (appearance.year !== year || !appearance.pdfUrl || !appearance.exam) continue;
        if (/modelo orientaciones/i.test(appearance.exam)) continue;
        if (year >= 2017 && year <= 2026) continue;
        const label = appearance.exam
          .replace(new RegExp(`^${year}\\s+`), "")
          .replace(" (numeración del corpus)", "");
        if (!exams.has(appearance.pdfUrl)) exams.set(appearance.pdfUrl, label);
      }
    }
    return [...exams].map(([url, label]) => ({
      url,
      label: `${label}${[1996, 2001, 2006].includes(year) ? " · reconstruido" : ""}`,
    })).sort((a, b) => examOrder(a.label) - examOrder(b.label)
      || sessionOrder(a.label) - sessionOrder(b.label)
      || a.label.localeCompare(b.label, "es", { numeric: true }));
  }

  async function openCourse(year) {
    const sequence = ++openSequence;
    currentYear = year;
    const orientationUrl = orientations.get(year);
    left.disabled = !orientations.has(year + 1);
    right.disabled = !orientations.has(year - 1);
    left.textContent = left.disabled ? "← Sin curso" : `← ${year}–${year + 1}`;
    right.textContent = right.disabled ? "Sin curso →" : `${year - 2}–${year - 1} →`;
    title.replaceChildren();
    const yearLabel = document.createElement("span");
    yearLabel.className = "archive-dialog-year";
    yearLabel.textContent = year;
    const courseLabel = document.createElement("small");
    courseLabel.className = "archive-dialog-course";
    courseLabel.textContent = `Curso ${year - 1}–${year}`;
    title.append(yearLabel, courseLabel);
    content.replaceChildren();
    addHeading("Orientaciones");
    addList([{ label: orientationUrl ? "Orientaciones del curso" : "Orientaciones no localizadas", url: orientationUrl }]);
    addHeading("Exámenes");
    addNote("Cargando exámenes…");
    if (!dialog.open) dialog.showModal();
    try {
      const documents = await loadDocuments();
      if (!dialog.open || sequence !== openSequence) return;
      content.lastElementChild.remove();
      const exams = getExams(documents, year);
      const placeholders = Array.from({ length: Math.max(0, 6 - exams.length) }, () => ({
        label: year === 2027 ? "Examen pendiente" : "Examen no localizado",
      }));
      addList([...exams, ...placeholders]);
      if (year === 2027) addNote("Los exámenes de esta convocatoria aún no están disponibles.");
      if (year === 1994) {
        addNote("Seis modelos atribuidos a 1994 por Academia Vélez y Scribd; fecha pendiente de cotejo con una convocatoria oficial. Sus materiales coinciden con la colección de 2004.");
        const sources = document.createElement("p");
        sources.append("Fuentes de la datación: ");
        for (const [label, url] of [
          ["Academia Vélez", "https://academiavelez.xyz/select_historia.php"],
          ["Scribd · modelo 1", "https://es.scribd.com/document/491133117/Examen-LOGSE-AND-1994-1"],
          ["Scribd · criterios", "https://es.scribd.com/document/491133178/Criterios-1994-1"],
        ]) {
          const link = document.createElement("a");
          link.href = url;
          link.target = "_blank";
          link.rel = "noopener noreferrer";
          link.textContent = label;
          if (sources.childElementCount) sources.append(" · ");
          sources.append(link);
        }
        content.append(sources);
      }
      if (year === 1996) addNote("Reconstrucción para lectura con el contenido de 1996 y la maquetación del examen de 2000; no es un facsímil original.");
      if (year === 2001) addNote("Reconstrucciones para lectura a partir del escaneo; incluyen criterios de 2001–02 como referencia.");
      if (year === 2006) addNote("Reconstrucciones para lectura, no oficiales y pendientes de cotejo con los originales.");
      if (year === 2018) addNote("La Junta no publicó el suplente de junio: es una reconstrucción no oficial a partir de las fotografías del original que publicó el profesor J. E. Viola.");
      if ([2014, 2016, 2026].includes(year)) addNote("La colección de exámenes disponibles para este curso está incompleta.");
      if (year >= 1994 && year <= 2001) addLogseArchiveNote(year, placeholders.length);
    } catch (error) {
      if (!dialog.open || sequence !== openSequence) return;
      content.lastElementChild.textContent = `No se pudieron cargar los exámenes (${error.message}). Cierra y vuelve a abrir el curso para reintentar.`;
    }
  }

  function navigate(offset) {
    const year = currentYear + offset;
    if (orientations.has(year)) openCourse(year);
  }

  left.addEventListener("click", () => navigate(1));
  right.addEventListener("click", () => navigate(-1));
  dialog.addEventListener("keydown", (event) => {
    if (event.altKey || event.ctrlKey || event.metaKey || event.shiftKey) return;
    if (event.key === "ArrowLeft" || event.key === "ArrowRight") {
      event.preventDefault();
      navigate(event.key === "ArrowLeft" ? 1 : -1);
    }
  });
  dialog.addEventListener("click", (event) => {
    if (event.target !== dialog) return;
    const rect = dialog.getBoundingClientRect();
    if (event.clientX < rect.left || event.clientX > rect.right || event.clientY < rect.top || event.clientY > rect.bottom) {
      dialog.close();
    }
  });
  dialog.addEventListener("touchstart", (event) => {
    touchStart = event.touches.length === 1 ? { x: event.touches[0].clientX, y: event.touches[0].clientY } : null;
  }, { passive: true });
  dialog.addEventListener("touchend", (event) => {
    if (!touchStart || event.changedTouches.length !== 1) return;
    const dx = event.changedTouches[0].clientX - touchStart.x;
    const dy = event.changedTouches[0].clientY - touchStart.y;
    touchStart = null;
    if (Math.abs(dx) >= 60 && Math.abs(dx) > Math.abs(dy) * 1.5) navigate(dx < 0 ? -1 : 1);
  }, { passive: true });
  dialog.addEventListener("touchcancel", () => { touchStart = null; });

  courses.forEach((element) => {
    const match = element.textContent.match(/((?:19|20)\d{2})[–-](\d{2})/);
    if (!match) return;
    const year = Number(match[1]) + 1;
    const orientationUrl = element.tagName === "A" ? element.getAttribute("href") : null;
    orientations.set(year, orientationUrl);
    const button = document.createElement("button");
    button.type = "button";
    const isCurrent = element.classList.contains("orientation-current");
    if (isCurrent) button.classList.add("orientation-current");
    if (element.hasAttribute("data-no-material")) button.classList.add("archive-no-material");
    button.setAttribute("aria-haspopup", "dialog");
    button.setAttribute("aria-label", `Abrir histórico de ${year}`);
    if (isCurrent) {
      const label = document.createElement("span");
      label.textContent = "CURSO VIGENTE";
      const course = document.createElement("strong");
      course.textContent = year;
      button.append(label, course);
    } else {
      button.textContent = year;
    }
    const icon = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    icon.setAttribute("class", "ext-icon");
    icon.setAttribute("viewBox", "0 0 24 24");
    icon.setAttribute("fill", "none");
    icon.setAttribute("stroke", "currentColor");
    icon.setAttribute("stroke-width", "2");
    icon.setAttribute("aria-hidden", "true");
    const arrow = document.createElementNS("http://www.w3.org/2000/svg", "path");
    arrow.setAttribute("d", "m6 9 6 6 6-6");
    icon.append(arrow);
    if (isCurrent) button.querySelector("strong").append(icon);
    else button.append(icon);
    button.addEventListener("click", () => openCourse(year));
    element.replaceWith(button);
  });

  function updateCourseStatuses(documents) {
    let withMaterial = 0;
    courses.forEach((element) => {
      const match = element.textContent.match(/((?:19|20)\d{2})[–-](\d{2})/);
      if (!match) return;
      const year = Number(match[1]) + 1;
      const button = archive.querySelector(`[aria-label="Abrir histórico de ${year}"]`);
      const count = getExams(documents, year).length;
      const hasOrientation = Boolean(orientations.get(year));
      const available = count + Number(hasOrientation);
      const total = Math.max(6, count) + 1;
      if (hasOrientation || count > 0) withMaterial++;
      const status = !hasOrientation && count === 0 ? "Sin material localizado"
        : hasOrientation && count >= 6 ? "Curso completo" : "Curso parcialmente completo";
      const description = `${status} · ${available} de ${total} archivos localizados`;
      button.classList.toggle("archive-no-material", !hasOrientation && count === 0);
      button.classList.toggle("archive-complete", hasOrientation && count >= 6);
      button.classList.toggle("archive-partial", available > 0 && available < total);
      button.style.setProperty("--archive-completion", `${available / total * 100}%`);
      button.setAttribute("aria-description", description);
      button.title = description;
    });
    coverage.textContent = `${withMaterial} de ${courses.length} cursos con material`;
  }

  loadDocuments().catch((error) => {
    coverage.textContent = `No se pudo comprobar el estado de los cursos (${error.message}).`;
  });
}

if (document.getElementById("archivo-orientaciones")) initArchive();

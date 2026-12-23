(() => {
  const button = document.getElementById("exam-generate");
  if (!button) return;
  const status = document.getElementById("exam-generator-status");
  const error = document.getElementById("exam-generator-error");
  const preview = document.getElementById("exam-preview");
  const generateButtons = [...document.querySelectorAll(".exam-generate:not(.exam-custom-submit)")];
  const customButton = document.getElementById("exam-generate-custom");
  const includeCustomQuestions = document.getElementById("exam-custom-include-questions");
  const followGuidelines = document.getElementById("exam-custom-follow-guidelines");
  const schoolLogo = document.getElementById("exam-custom-school-logo");
  const schoolLogos = new Map([
    ["portada-alta", { name: "IES Portada Alta", src: "assets/ies-portada-alta.jpg?v=3" }],
    ["pablo-picasso", { name: "IES Pablo Picasso", src: "assets/ies-pablo-picasso.png" }],
    ["las-lagunas", { name: "IES Las Lagunas", src: "assets/ies-las-lagunas.jpg" }],
  ]);
  const customQuestionFields = document.getElementById("exam-custom-question-fields");
  const saveButtons = [...document.querySelectorAll(".exam-save-pdf")];
  const saveFooter = document.getElementById("exam-save-footer");
  const headerTemplate = document.getElementById("exam-paper-header-template");
  const confirmDialog = document.getElementById("exam-confirm-dialog");
  const storageKey = "pau-he-generated-exam-v1";
  const mobileDocuments = window.matchMedia("(max-width: 620px)");
  const normalize = (text) => text.normalize("NFD").replace(/[\u0300-\u036f]/g, "")
    .toLocaleLowerCase("es").replace(/[^\p{L}\p{N}]+/gu, "");
  const shuffle = (items) => {
    const result = items.slice();
    for (let i = result.length - 1; i > 0; i--) {
      const j = Math.floor(Math.random() * (i + 1));
      [result[i], result[j]] = [result[j], result[i]];
    }
    return result;
  };
  const make = (tag, className, text) => {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined) node.textContent = text;
    return node;
  };
  let curriculum;
  let records;
  let textGroups;
  let questions;
  let activeExam = null;
  let pendingGeneration = "random";
  const customSearchRefreshers = new Map();
  const customVariantControls = new Map();

  function centerDocumentRows() {
    if (!mobileDocuments.matches) return;
    preview.querySelectorAll(".exam-document-row").forEach((row) => {
      row.scrollLeft = (row.scrollWidth - row.clientWidth) / 2;
    });
  }

  mobileDocuments.addEventListener("change", centerDocumentRows);

  function setButtonState(label, canRegenerate, disabled) {
    generateButtons.forEach((generateButton) => {
      generateButton.querySelector(".exam-generate-label").textContent = label;
      generateButton.querySelector(".exam-generate-icon").toggleAttribute("hidden", !canRegenerate);
      generateButton.disabled = disabled;
    });
    customButton.disabled = disabled;
    const hasExam = Boolean(activeExam);
    saveButtons.forEach((saveButton) => { saveButton.hidden = !hasExam; });
    saveFooter.hidden = !hasExam;
  }

  function saveExamAsPdf() {
    if (!activeExam) return;
    window.print();
  }

  function showNotice(message) {
    error.replaceChildren(make("p", "", message));
    error.hidden = false;
  }

  function showCustomizerError(message) {
    error.replaceChildren(make("p", "", message));
    error.hidden = false;
    status.textContent = "Revisa las opciones del simulacro personalizado.";
  }

  function showError(message) {
    error.replaceChildren(make("p", "", message));
    const retry = make("button", "exam-retry", "Reintentar");
    retry.type = "button";
    retry.addEventListener("click", load);
    error.append(retry);
    error.hidden = false;
    status.textContent = "No se pudo preparar el generador.";
    setButtonState(activeExam ? "Generar otro simulacro" : "Preparar simulacro", Boolean(activeExam), !activeExam);
  }

  async function load() {
    error.hidden = true;
    status.textContent = "Cargando las preguntas y los documentos disponibles…";
    generateButtons.forEach((generateButton) => { generateButton.disabled = true; });
    customButton.disabled = true;
    try {
      if (!Array.isArray(window.pauPracticeBank) || window.pauPracticeBank.length === 0) {
        throw new Error("No está disponible el banco de preguntas cortas.");
      }
      questions = [1, 2, 3, 4].map((block) => {
        const byPrompt = new Map();
        window.pauPracticeBank.forEach(([prompt, , number]) => {
          if (number === block && typeof prompt === "string" && prompt.trim()) byPrompt.set(normalize(prompt), prompt);
        });
        const bank = [...byPrompt.values()];
        if (!bank.length) throw new Error(`El banco no contiene preguntas para el bloque ${block}.`);
        return { block, bank };
      });
      const response = await fetch("data/documentos.json");
      if (!response.ok) throw new Error(`No se pudo cargar el banco de documentos (${response.status}).`);
      const data = await response.json();
      curriculum = data.curriculum?.units;
      records = new Map(data.documents?.map((record) => [record.id, record]));
      textGroups = new Map((data.textGroups || []).map((group) => [group[0], group]));
      if (!Array.isArray(curriculum) || records.size === 0) {
        throw new Error("El banco de documentos no contiene agrupaciones y fichas utilizables.");
      }
      ["II", "III"].forEach((group) => {
        if (!getDocuments(group).length || !curriculum.some((unit) => unit.group === group)) {
          throw new Error(`No hay documentos suficientes para la Agrupación ${group}.`);
        }
      });
      if (!curriculum.some((unit) => unit.group === "II") || !curriculum.some((unit) => unit.group === "III")) {
        throw new Error("No se han encontrado temas de las Agrupaciones II y III.");
      }
      initializeCustomizer();
      customButton.disabled = false;
      const restored = restoreStoredExam();
      if (restored.exam) {
        activeExam = restored.exam;
        restoreCustomizer(activeExam);
        renderExam(activeExam);
        setButtonState("Generar otro simulacro", true, false);
        status.textContent = "Se ha recuperado el último simulacro guardado.";
      } else {
        setButtonState("Preparar simulacro", false, false);
        status.textContent = "Listo para generar un simulacro aleatorio.";
      }
      if (restored.message) showNotice(restored.message);
    } catch (reason) {
      showError(reason instanceof Error ? reason.message : "Error desconocido al cargar los bancos.");
    }
  }

  function getDocuments(group) {
    const ids = new Set(curriculum.filter((unit) => unit.group === group)
      .flatMap((unit) => unit.documentIds || []));
    return [...ids].map((id) => records.get(id)).filter((record) => {
      if (!record) return false;
      if (record.type === "texto") return examSourceParagraphs(record).length > 0;
      return ["imagen", "grafico"].includes(record.type) && Boolean(record.image?.src);
    });
  }

  function populateSelect(id, items, label, valueForItem, searchTextForItem = label) {
    const select = document.getElementById(id);
    select.replaceChildren(new Option("Selecciona…", ""));
    items.forEach((item) => {
      const option = new Option(label(item), valueForItem(item));
      option.dataset.search = searchTextForItem(item);
      select.add(option);
    });
  }

  function bindSelectSearch(searchId, selectId) {
    const search = document.getElementById(searchId);
    const select = document.getElementById(selectId);
    let options = [];
    const refresh = () => { options = [...select.options].map((option) => ({
      label: option.textContent,
      value: option.value,
      searchText: option.dataset.search || option.textContent,
    })); };
    refresh();
    const filter = () => {
      const query = normalize(search.value);
      const selectedValue = select.value;
      const matches = options.filter((option, index) =>
        index === 0 || !query || normalize(option.searchText).includes(query));
      if (selectedValue && !matches.some((option) => option.value === selectedValue)) {
        const selected = options.find((option) => option.value === selectedValue);
        if (selected) matches.splice(1, 0, selected);
      }
      select.replaceChildren(...matches.map((option) => new Option(option.label, option.value)));
      select.value = matches.some((option) => option.value === selectedValue) ? selectedValue : "";
    };
    search.addEventListener("input", filter);
    select.addEventListener("change", () => {
      search.value = "";
      filter();
    });
    return refresh;
  }

  function customDocuments(group) {
    if (group) return getDocuments(group);
    return [...new Map(["II", "III"].flatMap(getDocuments).map((record) => [record.id, record])).values()];
  }

  function documentVariants(record) {
    if (!record || record.type !== "texto") return [];
    const ids = textGroups.get(record.id);
    if (!ids) return [];
    const selections = new Map();
    ids.forEach((id) => {
      const variant = records.get(id);
      if (!variant || !examSourceParagraphs(variant).length) return;
      const key = JSON.stringify([
        variant.text.join(" ").replace(/\s+/g, " ").trim(),
        variant.appearances?.some((appearance) => appearance.sourceReviewStatus === "transcription-copy") || false,
      ]);
      if (!selections.has(key)) selections.set(key, variant);
    });
    return [...selections.values()];
  }

  function createVariantControl(select) {
    const navigation = make("div", "exam-custom-variants");
    navigation.hidden = true;
    navigation.setAttribute("role", "group");
    navigation.setAttribute("aria-label", `Variaciones de ${select.previousElementSibling.textContent.toLowerCase()}`);
    const previous = make("button", "", "←");
    const label = make("span", "exam-custom-variant-label");
    const next = make("button", "", "→");
    previous.type = next.type = "button";
    previous.setAttribute("aria-label", "Variación anterior");
    next.setAttribute("aria-label", "Variación siguiente");
    label.setAttribute("aria-live", "polite");
    navigation.append(previous, label, next);
    select.after(navigation);
    let variants = [];
    let index = 0;
    function render() {
      navigation.hidden = variants.length < 2;
      if (!variants.length) return;
      const years = [...new Set((variants[index].appearances || []).map((appearance) => appearance.year))].sort();
      label.textContent = `Variación ${index + 1} de ${variants.length}${years.length ? ` · ${years.join(", ")}` : ""}`;
      previous.disabled = index === 0;
      next.disabled = index === variants.length - 1;
    }
    previous.addEventListener("click", () => { index--; render(); });
    next.addEventListener("click", () => { index++; render(); });
    return {
      update() {
        variants = documentVariants(records.get(select.value));
        index = 0;
        render();
      },
      get() { return variants.length > 1 ? variants[index].id : null; },
      set(id) {
        const selected = variants.findIndex((variant) => variant.id === id);
        index = selected < 0 ? 0 : selected;
        render();
      },
    };
  }

  function updateCustomizerOptions() {
    const specifications = [
      { route: "a", documentGroup: "II", themeGroup: "III" },
      { route: "b", documentGroup: "III", themeGroup: "II" },
    ];
    specifications.forEach(({ route, documentGroup, themeGroup }) => {
      const strict = followGuidelines.checked;
      const documents = customDocuments(strict ? documentGroup : null);
      const themes = curriculum.filter((unit) => !strict || unit.group === themeGroup);
      document.getElementById(`exam-custom-${route}-legend`).textContent =
        `Itinerario ${route.toUpperCase()} · documentos${strict ? ` (Agrupación ${documentGroup})` : ""}`;
      [1, 2].forEach((number) => {
        const documentId = `exam-custom-${route}-document-${number}`;
        const themeId = `exam-custom-${route}-theme-${number}`;
        document.getElementById(`${themeId}-label`).textContent =
          `Subbloque ${number}${strict ? ` (Agrupación ${themeGroup})` : ""}`;
        const documentSelect = document.getElementById(documentId);
        const themeSelect = document.getElementById(themeId);
        const selectedDocument = documentSelect.value;
        const selectedTheme = themeSelect.value;
        populateSelect(
          documentId,
          documents,
          (record) => record.title,
          (record) => record.id,
          (record) => [
            record.title,
            record.date,
            record.sourceCaption,
            ...(record.tags || []),
            ...(record.commentary || []).flatMap((section) => [section.title, section.text]),
          ].join(" "),
        );
        populateSelect(
          themeId,
          themes,
          (unit) => `${strict ? "" : `Agrupación ${unit.group} · `}Bloque ${unit.block} · Subbloque ${unit.number}: ${unit.title}`,
          (unit) => unit.id,
        );
        documentSelect.value = [...documentSelect.options].some((option) => option.value === selectedDocument) ? selectedDocument : "";
        themeSelect.value = [...themeSelect.options].some((option) => option.value === selectedTheme) ? selectedTheme : "";
        let variantControl = customVariantControls.get(documentId);
        if (!variantControl) {
          variantControl = createVariantControl(documentSelect);
          customVariantControls.set(documentId, variantControl);
          documentSelect.addEventListener("change", () => variantControl.update());
        }
        const previousVariant = variantControl.get();
        variantControl.update();
        if (documentSelect.value === selectedDocument) variantControl.set(previousVariant);
        [documentId, themeId].forEach((id) => {
          document.getElementById(`${id}-search`).value = "";
          const refresh = customSearchRefreshers.get(id);
          if (refresh) refresh();
          else customSearchRefreshers.set(id, bindSelectSearch(`${id}-search`, id));
        });
      });
    });
  }

  function initializeCustomizer() {
    populateSelect("exam-custom-school-logo", [...schoolLogos], ([, logo]) => logo.name, ([id]) => id);
    schoolLogo.options[0].textContent = "Universidades Públicas de Andalucía";
    bindSelectSearch("exam-custom-school-logo-search", "exam-custom-school-logo");
    questions.forEach(({ block, bank }) => {
      const selectId = `exam-custom-question-choice-${block}`;
      populateSelect(selectId, bank, (prompt) => prompt, (prompt) => prompt);
      bindSelectSearch(`exam-custom-question-search-${block}`, selectId);
      document.getElementById(selectId).addEventListener("change", (event) => {
        if (event.currentTarget.value) {
          document.getElementById(`exam-custom-question-${block}`).value = event.currentTarget.value;
        }
      });
    });
    updateCustomizerOptions();
    followGuidelines.addEventListener("change", updateCustomizerOptions);
    includeCustomQuestions.addEventListener("change", () => {
      customQuestionFields.hidden = !includeCustomQuestions.checked;
      customQuestionFields.querySelectorAll("input, select, textarea").forEach((field) => {
        field.disabled = !includeCustomQuestions.checked;
      });
    });
    customQuestionFields.querySelectorAll("input, select, textarea").forEach((field) => {
      field.disabled = !includeCustomQuestions.checked;
    });
    customQuestionFields.hidden = !includeCustomQuestions.checked;
  }

  function restoreCustomizer(exam) {
    if (exam.mode !== "custom") return;
    followGuidelines.checked = exam.followGuidelines;
    schoolLogo.value = exam.schoolLogo;
    updateCustomizerOptions();
    includeCustomQuestions.checked = exam.questions.length > 0;
    customQuestionFields.hidden = !includeCustomQuestions.checked;
    customQuestionFields.querySelectorAll("input, select, textarea").forEach((field) => {
      field.disabled = !includeCustomQuestions.checked;
    });
    customQuestionFields.querySelectorAll('input[type="search"]').forEach((field) => {
      field.value = "";
    });
    customQuestionFields.querySelectorAll("textarea").forEach((field, index) => {
      field.value = exam.questions[index]?.prompt || "";
    });
    questions.forEach(({ block, bank }) => {
      const prompt = exam.questions.find((question) => question.block === block)?.prompt;
      const select = document.getElementById(`exam-custom-question-choice-${block}`);
      select.value = prompt ? bank.find((option) => normalize(option) === normalize(prompt)) || "" : "";
    });
    exam.routes.forEach(({ route, documents, documentVariantIds, themes }) => {
      const key = route.toLocaleLowerCase("es");
      documents.forEach((record, index) => {
        const id = `exam-custom-${key}-document-${index + 1}`;
        document.getElementById(id).value = record.id;
        const control = customVariantControls.get(id);
        control.update();
        control.set(documentVariantIds?.[index]);
      });
      themes.forEach((unit, index) => {
        document.getElementById(`exam-custom-${key}-theme-${index + 1}`).value = unit.id;
      });
    });
    document.getElementById("exam-customizer").open = true;
  }

  function makeQuestionList(selectedQuestions) {
    const list = make("ol", "exam-short-questions");
    selectedQuestions.forEach(({ block, prompt }) => {
      const item = make("li", "exam-short-question");
      item.dataset.block = String(block);
      item.append(make("p", "", prompt));
      list.append(item);
    });
    return list;
  }

  function examSourceParagraphs(record) {
    if (!Array.isArray(record.text) || (!record.appearances?.length && record.origin !== "propio")) return [];
    return record.text.flatMap((text, index) =>
      typeof text === "string" && text.trim() ? [{ text, index }] : []);
  }

  function examImageAspect(image) {
    const crop = image.crop;
    return image.width / image.height * (crop
      ? crop.width / crop.imageWidth * crop.imageHeight / crop.height
      : 1);
  }

  function appendExamImage(parent, imageData, title, caption) {
    const image = make("img", "exam-source-image");
    image.src = imageData.src;
    image.alt = imageData.alt || title;
    image.loading = "eager";
    image.width = imageData.width;
    image.height = imageData.height;
    if (imageData.filter) image.style.filter = imageData.filter;
    const imageContainer = make("div", "exam-image-container");
    let cropFrame = null;
    const crop = imageData.crop;
    if (crop) {
      const cropAspect = examImageAspect(imageData);
      cropFrame = make("span", "exam-image-crop");
      cropFrame.style.setProperty("--exam-image-crop-aspect", cropAspect);
      cropFrame.style.setProperty("--exam-image-crop-max-width", `${480 * cropAspect}px`);
      cropFrame.style.setProperty("--exam-image-crop-mobile-max-width", `${360 * cropAspect}px`);
      image.style.setProperty("--exam-crop-image-width", `${100 * crop.imageWidth / crop.width}%`);
      image.style.setProperty("--exam-crop-image-height", `${100 * crop.imageHeight / crop.height}%`);
      image.style.setProperty("--exam-crop-image-left", `${100 * crop.left / crop.width}%`);
      image.style.setProperty("--exam-crop-image-top", `${100 * crop.top / crop.height}%`);
      cropFrame.append(image);
    }
    image.addEventListener("error", () => {
      image.hidden = true;
      imageContainer.hidden = true;
      parent.append(make("p", "exam-image-error", "No se pudo cargar esta imagen del banco de documentos."));
    }, { once: true });
    imageContainer.append(cropFrame || image);
    parent.append(imageContainer);
    if (caption) parent.append(make("p", "exam-image-caption", caption.replace(/\*/g, "")));
  }

  function makeDocumentCard(record, group, index) {
    const card = make("article", record.type === "texto" ? "exam-document exam-document-text" : "exam-document");
    card.dataset.documentId = record.id;
    card.dataset.group = group;
    const heading = make("h4", "", `Documento ${index + 1}`);
    card.append(heading);
    if (record.type === "texto") {
      const text = make("div", "exam-source-text");
      if (record.textLayout === "verse-pair") text.classList.add("exam-verse-pair");
      if (record.textLayout === "verse") text.classList.add("exam-verse");
      const attributionStart = record.text.length - (record.attributionParagraphs || 0);
      examSourceParagraphs(record).forEach(({ text: paragraph, index: paragraphIndex }) => {
        const attribution = paragraphIndex >= attributionStart;
        const heading = record.headingParagraphs?.includes(paragraphIndex);
        const className = attribution
          ? "exam-text-attribution"
          : heading
            ? `exam-text-heading${record.centerHeadings === false ? "" : " is-centered"}`
            : "exam-text-body";
        text.append(make("p", className, paragraph));
      });
      card.append(text);
    } else {
      const images = [record.image, ...(record.image.additionalImages || [])];
      if (record.imageLayout === "pair") {
        const pair = make("div", "exam-image-pair");
        images.forEach((image) => {
          const item = make("div", "exam-image-item");
          appendExamImage(item, image, record.title, image.examCaption?.text);
          pair.append(item);
        });
        card.append(pair);
        if (!images.some((image) => image.examCaption?.text) && record.examCaption?.text) {
          card.append(make("p", "exam-image-caption", record.examCaption.text.replace(/\*/g, "")));
        }
      } else {
        appendExamImage(card, record.image, record.title, record.image.examCaption?.text || record.examCaption?.text);
      }
    }
    return card;
  }

  function makeThemeList(themes) {
    const list = make("ol", "exam-themes");
    themes.forEach((unit) => {
      const item = make("li", "exam-theme");
      item.dataset.group = unit.group;
      item.dataset.themeId = unit.id;
      const title = unit.title.trim();
      item.append(make("p", "", /[.!?…]$/.test(title) ? title : `${title}.`));
      list.append(item);
    });
    return list;
  }

  function makePartTable(title, instruction, content, className = "") {
    const table = make("table", `exam-part-table ${className}`.trim());
    const body = make("tbody");
    const rows = Array.isArray(content)
      ? content.map((row) => Array.isArray(row) ? row : [row])
      : [[content]];
    const columnCount = Math.max(1, ...rows.map((row) => row.length));
    const headingRow = make("tr");
    const headingCell = make("td");
    headingCell.colSpan = columnCount;
    headingCell.append(
      make("h4", "exam-part-title", title),
      make("p", "exam-instruction", instruction),
    );
    headingRow.append(headingCell);
    body.append(headingRow);
    rows.forEach((rowContent) => {
      const contentRow = make("tr");
      rowContent.forEach((cellContent) => {
        const contentCell = make("td");
        if (rowContent.length === 1 && columnCount > 1) contentCell.colSpan = columnCount;
        contentCell.append(cellContent);
        contentRow.append(contentCell);
      });
      body.append(contentRow);
    });
    table.append(body);
    return table;
  }

  function makeExamInstructions(includeQuestions) {
    const box = make("table", "exam-paper-instructions");
    box.setAttribute("aria-label", "Instrucciones del examen");
    const body = make("tbody");
    const instructions = [
      "a) Duración: 1 hora y 30 minutos.",
      includeQuestions
        ? "b) Todas las cuestiones deben responderse en el papel entregado para la realización del examen y nunca en los folios que contienen los enunciados."
        : "b) Todas las respuestas deben escribirse en el papel entregado para la realización del examen y nunca en los folios que contienen los enunciados.",
      "c) Este examen está estructurado en bloques. Deberá responder a lo que se indica en cada bloque.",
      "d) La valoración de cada apartado se indica en este.",
      `e) La falta de adecuación a lo solicitado en el enunciado de las distintas preguntas, la coherencia, cohesión, corrección gramatical, léxica y ortográfica, así como su presentación de las respuestas dadas por el alumnado podrán reducir la puntuación del conjunto de los ${includeQuestions ? "tres" : "dos"} bloques hasta 1 punto.`,
    ];
    const firstRow = make("tr");
    const heading = make("th", "exam-paper-instructions-title", "Instrucciones:");
    heading.rowSpan = instructions.length;
    heading.scope = "rowgroup";
    firstRow.append(heading, make("td", "exam-paper-instruction", instructions[0]));
    body.append(firstRow);
    instructions.slice(1).forEach((instruction) => {
      const row = make("tr");
      row.append(make("td", "exam-paper-instruction", instruction));
      body.append(row);
    });
    box.append(body);
    return box;
  }

  function makeRoute(route, routeDocuments, documentGroup, themes) {
    const section = make("section", "exam-route");
    section.dataset.route = route;
    section.append(make("h3", "exam-route-title", `ITINERARIO ${route}`));
    const documentColumns = routeDocuments.map((record, index) =>
      makeDocumentCard(record, documentGroup, index));
    if (routeDocuments.every((record) => record.type === "imagen" && record.imageLayout !== "pair")) {
      documentColumns.forEach((card, index) => {
        const image = routeDocuments[index].image;
        const other = routeDocuments[1 - index].image;
        card.classList.add("exam-print-matched-image");
        card.style.setProperty("--exam-own-height-ratio", 1 / examImageAspect(image));
        card.style.setProperty("--exam-peer-height-ratio", 1 / examImageAspect(other));
        card.style.setProperty("--exam-own-natural-height", `${image.crop ? 99999 : image.height}px`);
        card.style.setProperty("--exam-peer-natural-height", `${other.crop ? 99999 : other.height}px`);
      });
    }
    const documentCriteria = make("p", "exam-document-final-instruction");
    documentCriteria.append(
      "a) Analice el hecho histórico a que hace referencia el documento elegido.",
      make("br"),
      "b) Explique el contexto histórico y las consecuencias de este acontecimiento."
    );
    const documentTable = makePartTable(
      "II. DOCUMENTO (hasta 4 puntos, de 0 a 2 puntos por pregunta respondida)",
      "Responda los enunciados de UNO de los dos documentos siguientes:",
      [documentColumns, [documentCriteria]],
      "exam-document-part",
    );
    const themeTable = makePartTable(
      "III. TEMA (de 0 a 3 puntos)",
      "Responda a UNO de los dos siguientes temas:",
      makeThemeList(themes),
      "exam-theme-part",
    );
    const routeTable = make("table", "exam-part-table exam-document-part exam-theme-part");
    const routeBody = make("tbody");
    const documentRows = [...documentTable.querySelectorAll("tbody > tr")];
    documentRows[1].classList.add("exam-document-row");
    documentRows[1].tabIndex = 0;
    documentRows[1].setAttribute("aria-label", "Documentos: desplaza horizontalmente para ver ambos");
    documentRows.at(-1).classList.add("exam-document-criteria-row");
    const themeRows = [...themeTable.querySelectorAll("tbody > tr")];
    themeRows[0].classList.add("exam-theme-heading-row");
    documentRows.forEach((row) => routeBody.append(row));
    themeRows.forEach((row) => {
      row.querySelector("td").colSpan = 2;
      routeBody.append(row);
    });
    routeTable.append(routeBody);
    section.append(routeTable);
    return section;
  }

  function hydrateExam(saved) {
    if (!saved || ![1, 2].includes(saved.version) || !Array.isArray(saved.questions) || !Array.isArray(saved.routes)
        || saved.routes.length !== 2 || (saved.version === 1 && saved.questions.length !== 4)
        || (saved.version === 2 && (saved.mode !== "custom" || ![0, 4].includes(saved.questions.length)))) {
      throw new Error("El simulacro guardado tiene un formato no válido.");
    }
    const savedLogo = saved.schoolLogo === true ? "portada-alta"
      : saved.schoolLogo === false || saved.schoolLogo === undefined ? "" : saved.schoolLogo;
    if ((saved.followGuidelines !== undefined && typeof saved.followGuidelines !== "boolean")
        || typeof savedLogo !== "string" || (savedLogo && !schoolLogos.has(savedLogo))) {
      throw new Error("Las opciones del simulacro guardado no son válidas.");
    }
    const strict = saved.version === 1 || saved.followGuidelines !== false;
    const selectedQuestions = saved.questions.map((entry, index) => {
      const expectedBlock = index + 1;
      if (!entry || entry.block !== expectedBlock || typeof entry.prompt !== "string" || !entry.prompt.trim()
          || (saved.version === 1 && !questions[index].bank.includes(entry.prompt))) {
        throw new Error("El simulacro guardado ya no coincide con las preguntas disponibles.");
      }
      return { block: expectedBlock, prompt: entry.prompt };
    });
    const specifications = [
      { route: "A", documentGroup: "II", themeGroup: "III" },
      { route: "B", documentGroup: "III", themeGroup: "II" },
    ];
    const usedDocuments = new Set();
    const routes = specifications.map((specification, index) => {
      const entry = saved.routes[index];
      if (!entry || entry.route !== specification.route
          || entry.documentGroup !== specification.documentGroup
          || entry.themeGroup !== specification.themeGroup
          || !Array.isArray(entry.documentIds) || entry.documentIds.length !== 2
          || !Array.isArray(entry.themeIds) || entry.themeIds.length !== 2) {
        throw new Error("El simulacro guardado ya no coincide con los itinerarios disponibles.");
      }
      const availableDocuments = new Map(customDocuments(strict ? specification.documentGroup : null).map((record) => [record.id, record]));
      const documents = entry.documentIds.map((id) => {
        const record = availableDocuments.get(id);
        if (typeof id !== "string" || !record || (strict && usedDocuments.has(id))) {
          throw new Error("Un documento del simulacro guardado ya no está disponible.");
        }
        usedDocuments.add(id);
        return record;
      });
      const documentVariantIds = entry.documentVariantIds === undefined ? [null, null] : entry.documentVariantIds;
      if (!Array.isArray(documentVariantIds) || documentVariantIds.length !== 2
          || documentVariantIds.some((id, i) => id !== null
            && (typeof id !== "string" || !documentVariants(documents[i]).some((variant) => variant.id === id)))) {
        throw new Error("Una variación del simulacro guardado ya no está disponible.");
      }
      const availableThemes = new Map(curriculum
        .filter((unit) => !strict || unit.group === specification.themeGroup)
        .map((unit) => [unit.id, unit]));
      const themes = entry.themeIds.map((id) => availableThemes.get(id));
      if (themes.some((unit) => !unit) || (strict && new Set(entry.themeIds).size !== 2)) {
        throw new Error("Un tema del simulacro guardado ya no está disponible.");
      }
      return { ...specification, documents, documentVariantIds, themes };
    });
    return { version: saved.version, mode: saved.version === 2 ? "custom" : "random",
      followGuidelines: strict, schoolLogo: saved.version === 2 ? savedLogo : "",
      questions: selectedQuestions, routes };
  }

  function restoreStoredExam() {
    let raw;
    try {
      raw = localStorage.getItem(storageKey);
    } catch (reason) {
      return { exam: null, message: "El navegador no permite acceder al almacenamiento local; el simulacro no se conservará al recargar." };
    }
    if (!raw) return { exam: null, message: "" };
    try {
      return { exam: hydrateExam(JSON.parse(raw)), message: "" };
    } catch (reason) {
      try {
        localStorage.removeItem(storageKey);
      } catch (storageReason) {
        return { exam: null, message: "No se pudo recuperar ni descartar el simulacro guardado; el almacenamiento local no está disponible." };
      }
      return { exam: null, message: "El simulacro guardado ya no coincide con los materiales disponibles y se ha descartado." };
    }
  }

  function persistExam(exam) {
    const saved = {
      version: exam.mode === "custom" ? 2 : 1,
      ...(exam.mode === "custom" ? { mode: "custom" } : {}),
      ...(exam.mode === "custom" ? { followGuidelines: exam.followGuidelines, schoolLogo: exam.schoolLogo } : {}),
      questions: exam.questions,
      routes: exam.routes.map(({ route, documentGroup, themeGroup, documents: routeDocuments, documentVariantIds, themes: routeThemes }) => ({
        route,
        documentGroup,
        themeGroup,
        documentIds: routeDocuments.map((record) => record.id),
        ...(exam.mode === "custom" ? { documentVariantIds } : {}),
        themeIds: routeThemes.map((unit) => unit.id),
      })),
    };
    try {
      localStorage.setItem(storageKey, JSON.stringify(saved));
      return "";
    } catch (reason) {
      return "El simulacro se generó, pero el navegador no pudo guardarlo; no se conservará al recargar.";
    }
  }

  function selectExam() {
    const selectedQuestions = questions.map(({ block, bank }) => ({ block, prompt: shuffle(bank)[0] }));
    const pools = { II: shuffle(getDocuments("II")), III: shuffle(getDocuments("III")) };
    const themes = {
      II: shuffle(curriculum.filter((unit) => unit.group === "II")),
      III: shuffle(curriculum.filter((unit) => unit.group === "III")),
    };
    const usedDocuments = new Set();
    const specifications = [
      { route: "A", documentGroup: "II", themeGroup: "III" },
      { route: "B", documentGroup: "III", themeGroup: "II" },
    ];
    const routes = specifications.map(({ route, documentGroup, themeGroup }) => {
      const routeDocuments = pools[documentGroup].filter((record) => !usedDocuments.has(record.id)).slice(0, 2);
      if (routeDocuments.length < 2) throw new Error(`No quedan dos documentos distintos para la Agrupación ${documentGroup}.`);
      routeDocuments.forEach((record) => usedDocuments.add(record.id));
      const routeThemes = themes[themeGroup].splice(0, 2);
      if (routeThemes.length < 2) throw new Error(`No quedan dos temas para la Agrupación ${themeGroup}.`);
      return { route, documentGroup, themeGroup, documents: routeDocuments, themes: routeThemes };
    });
    return { version: 1, mode: "random", questions: selectedQuestions, routes };
  }

  function readCustomExam() {
    const selectedQuestions = includeCustomQuestions.checked
      ? [1, 2, 3, 4].map((block) => ({
        block,
        prompt: document.getElementById(`exam-custom-question-${block}`).value.trim(),
      }))
      : [];
    if (selectedQuestions.some(({ prompt }) => !prompt)) {
      throw new Error("Escribe las cuatro cuestiones o desactiva «Incluir las cuatro cuestiones».");
    }

    const specifications = [
      { route: "A", key: "a", documentGroup: "II", themeGroup: "III" },
      { route: "B", key: "b", documentGroup: "III", themeGroup: "II" },
    ];
    const usedDocuments = new Set();
    const routes = specifications.map(({ route, key, documentGroup, themeGroup }) => {
      const availableDocuments = new Map(customDocuments(followGuidelines.checked ? documentGroup : null).map((record) => [record.id, record]));
      const availableThemes = new Map(curriculum
        .filter((unit) => !followGuidelines.checked || unit.group === themeGroup)
        .map((unit) => [unit.id, unit]));
      const documentIds = [1, 2].map((number) =>
        document.getElementById(`exam-custom-${key}-document-${number}`).value);
      const documentVariantIds = [1, 2].map((number) =>
        customVariantControls.get(`exam-custom-${key}-document-${number}`).get());
      const themeIds = [1, 2].map((number) =>
        document.getElementById(`exam-custom-${key}-theme-${number}`).value);
      const documents = documentIds.map((id) => availableDocuments.get(id));
      const themes = themeIds.map((id) => availableThemes.get(id));
      if (documents.some((record) => !record) || (followGuidelines.checked && new Set(documentIds).size !== 2)) {
        throw new Error(`Elige dos documentos${followGuidelines.checked ? " distintos" : ""} para el itinerario ${route}.`);
      }
      if (followGuidelines.checked && documents.some((record) => usedDocuments.has(record.id))) {
        throw new Error("No se puede repetir un documento en los dos itinerarios.");
      }
      documents.forEach((record) => usedDocuments.add(record.id));
      if (themes.some((unit) => !unit) || (followGuidelines.checked && new Set(themeIds).size !== 2)) {
        throw new Error(`Elige dos subbloques${followGuidelines.checked ? " distintos" : ""} para el itinerario ${route}.`);
      }
      return { route, documentGroup, themeGroup, documents, documentVariantIds, themes };
    });
    return { version: 2, mode: "custom", followGuidelines: followGuidelines.checked,
      schoolLogo: schoolLogo.value, questions: selectedQuestions, routes };
  }

  function renderExam(exam) {
    const paper = make("article", "exam-paper");
    paper.setAttribute("aria-label", "Simulacro de examen completo");
    paper.append(headerTemplate.content.cloneNode(true));
    if (exam.schoolLogo) {
      const logo = paper.querySelector(".exam-logo-cell img");
      const selectedLogo = schoolLogos.get(exam.schoolLogo);
      logo.src = selectedLogo.src;
      logo.alt = selectedLogo.name;
      logo.classList.add("exam-school-logo");
    }
    const hasQuestions = exam.questions.length > 0;
    const statusLabel = paper.querySelector(".exam-paper-status");
    statusLabel.textContent = exam.mode === "custom"
      ? "SIMULACRO PERSONALIZADO · MATERIAL DE PRÁCTICA"
      : "SIMULACRO ALEATORIO · MATERIAL DE PRÁCTICA";
    paper.append(makeExamInstructions(hasQuestions));
    paper.append(make("p", "exam-block-intro", hasQuestions
      ? "El examen consta de TRES BLOQUES (CUESTIONES, DOCUMENTO Y TEMA) que deberán responderse según lo indicado"
      : "El examen consta de DOS BLOQUES (DOCUMENTO Y TEMA) que deberán responderse según lo indicado"));
    if (hasQuestions) {
      paper.append(make("h3", "exam-route-title exam-common-title", "COMÚN A AMBOS ITINERARIOS"));
      const common = make("section", "exam-common");
      const commonInstruction = make("p", "exam-instruction");
      commonInstruction.append(
        "Responda a ",
        make("strong", "", "DOS de las cuatro cuestiones"),
        " planteadas:",
      );
      common.append(
        make("h3", "exam-part-title", "I. CUESTIONES (hasta 3 puntos en total, de 0 a 1,5 puntos por pregunta respondida)"),
        commonInstruction,
        makeQuestionList(exam.questions),
      );
      paper.append(common);
    }
    const routeChoice = make("p", "exam-route-choice");
    routeChoice.append(
      "Elija\u00a0",
      make("strong", "", "UNO"),
      "\u00a0de los dos\u00a0",
      make("strong", "", "ITINERARIOS"),
      " y responda en ellos a lo que se le solicita en los apartados II. DOCUMENTOS y III. TEMAS:"
    );
    paper.append(routeChoice);
    exam.routes.forEach(({ route, documents: routeDocuments, documentVariantIds, documentGroup, themes }) => {
      const selectedDocuments = routeDocuments.map((record, index) => {
        const variantId = documentVariantIds?.[index];
        const variant = variantId && documentVariants(record).find((item) => item.id === variantId);
        return variant ? { ...variant, id: record.id } : record;
      });
      paper.append(makeRoute(route, selectedDocuments, documentGroup, themes));
    });
    preview.replaceChildren(paper);
    centerDocumentRows();
  }

  function generate() {
    if (button.disabled) return;
    setButtonState("Preparando simulacro…", false, true);
    error.hidden = true;
    try {
      const nextExam = selectExam();
      renderExam(nextExam);
      preview.querySelector(".exam-paper").classList.add("exam-paper-reveal");
      activeExam = nextExam;
      const storageWarning = persistExam(activeExam);
      setButtonState("Generar otro simulacro", true, false);
      status.textContent = storageWarning
        ? "Simulacro generado, pero no se conservará al recargar."
        : "Simulacro generado y guardado en este navegador.";
      if (storageWarning) showNotice(storageWarning);
    } catch (reason) {
      showError(reason instanceof Error ? reason.message : "No se pudo generar el simulacro.");
    }
  }

  function generateCustom() {
    if (customButton.disabled) return;
    let nextExam;
    try {
      nextExam = readCustomExam();
    } catch (reason) {
      showCustomizerError(reason instanceof Error ? reason.message : "No se pudo validar el simulacro personalizado.");
      return;
    }
    setButtonState("Preparando simulacro…", false, true);
    error.hidden = true;
    try {
      renderExam(nextExam);
      preview.querySelector(".exam-paper").classList.add("exam-paper-reveal");
      activeExam = nextExam;
      const storageWarning = persistExam(activeExam);
      setButtonState("Generar otro simulacro", true, false);
      status.textContent = storageWarning
        ? "Simulacro personalizado generado, pero no se conservará al recargar."
        : "Simulacro personalizado generado y guardado en este navegador.";
      if (storageWarning) showNotice(storageWarning);
    } catch (reason) {
      showError(reason instanceof Error ? reason.message : "No se pudo generar el simulacro personalizado.");
    }
  }

  generateButtons.forEach((generateButton) => generateButton.addEventListener("click", () => {
    pendingGeneration = "random";
    if (activeExam) confirmDialog.showModal();
    else generate();
  }));
  customButton.addEventListener("click", () => {
    pendingGeneration = "custom";
    if (activeExam) confirmDialog.showModal();
    else generateCustom();
  });
  saveButtons.forEach((saveButton) => saveButton.addEventListener("click", saveExamAsPdf));
  confirmDialog.addEventListener("submit", (event) => {
    const action = event.submitter?.value;
    if (action !== "regenerate") return;
    event.preventDefault();
    confirmDialog.close(action);
    if (pendingGeneration === "custom") generateCustom();
    else generate();
  });

  load();
})();

(() => {
  document.querySelectorAll(".guide-print").forEach((button) => {
    button.addEventListener("click", () => window.print());
  });

  let closedExamples = [];
  window.addEventListener("beforeprint", () => {
    closedExamples = [...document.querySelectorAll(".guide-example:not([open])")];
    closedExamples.forEach((example) => { example.open = true; });
  });
  window.addEventListener("afterprint", () => {
    closedExamples.forEach((example) => { example.open = false; });
    closedExamples = [];
  });

  const dialog = document.querySelector(".guide-image-dialog");
  const title = dialog.querySelector("#guide-image-title");
  const image = dialog.querySelector("img");
  const documentLink = dialog.querySelector(".guide-image-document");

  document.querySelectorAll(".guide-image-link").forEach((link) => {
    link.addEventListener("click", (event) => {
      if (event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
      event.preventDefault();
      title.textContent = link.dataset.title;
      image.alt = link.dataset.alt;
      image.src = link.href;
      documentLink.href = `documentos.html#documento=${encodeURIComponent(link.dataset.document)}`;
      dialog.showModal();
    });
  });

  dialog.querySelector(".guide-image-close").addEventListener("click", () => dialog.close());
  dialog.addEventListener("click", (event) => {
    if (event.target === dialog) dialog.close();
  });
})();

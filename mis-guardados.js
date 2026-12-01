(() => {
  const buttons = [...document.querySelectorAll("[data-library-tab]")];
  const documents = document.querySelector("#library-documents");
  const questions = document.querySelector("#library-questions");
  function select(tab) {
    documents.hidden = tab === "questions";
    questions.hidden = tab === "documents";
    buttons.forEach((button) => button.setAttribute("aria-pressed", String(button.dataset.libraryTab === tab)));
  }
  buttons.forEach((button) => button.addEventListener("click", () => select(button.dataset.libraryTab)));
  select(new URLSearchParams(location.search).get("tipo") === "preguntas" ? "questions" : "all");
})();

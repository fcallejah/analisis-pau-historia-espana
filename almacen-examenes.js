(() => {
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

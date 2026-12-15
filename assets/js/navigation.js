/* Progressive navigation. The static breadcrumbs and links remain usable without JS. */
(() => {
  "use strict";
  const root = new URL("../../", document.currentScript.src);
  const url = path => new URL(path, root).href;
  const $ = (selector, node = document) => node.querySelector(selector);
  const el = (tag, cls, text) => {
    const node = document.createElement(tag);
    if (cls) node.className = cls;
    if (text) node.textContent = text;
    return node;
  };
  const page = location.pathname.slice(root.pathname.length).replace(/(^|\/)$/, "$1index.html");
  const home = page === "index.html";
  const paths = {
    search: "M20.5 20.5 16 16 M10.5 18a7.5 7.5 0 1 1 0-15 7.5 7.5 0 1 1 0 15",
    mark: "M6 3.5h12v17l-6-4-6 4z",
    menu: "M3 6h18M3 12h18M3 18h18",
    close: "M5 5l14 14M19 5 5 19",
    arrow: "M4 12h16m-7-7 7 7-7 7",
  };
  function icon(key) {
    const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    svg.setAttribute("viewBox", "0 0 24 24");
    svg.setAttribute("aria-hidden", "true");
    svg.classList.add("cn-icon");
    const path = document.createElementNS(svg.namespaceURI, "path");
    path.setAttribute("d", paths[key]);
    svg.append(path);
    return svg;
  }
  function button(label, glyph, action, cls = "") {
    const b = el("button", "cn-button " + cls);
    b.type = "button";
    if (glyph) b.append(icon(glyph));
    b.append(el("span", "", label));
    b.setAttribute("aria-label", label);
    b.addEventListener("click", action);
    return b;
  }
  function link(label, path, cls) {
    const a = el("a", cls, label);
    a.href = url(path);
    return a;
  }

  const nav = el("div", "cn-bar"), inner = el("div", "cn-inner");
  const logo = link("CitoNauta", "index.html", "cn-brand");
  const menu = el("nav", "cn-menu");
  menu.id = "cn-links";
  menu.setAttribute("aria-label", "Navegación principal");
  const links = [["Inicio","index.html"],["Catálogo","catalogo/index.html"],["Rutas","index.html#comenzar"],
    ["Mapa curricular","mapa/index.html"],["Evaluaciones","evaluaciones/index.html"]];
  for (const [label, path] of links) menu.append(link(label, path));
  function activeLink() {
    const index = home ? (/^#(comenzar|rutas)/.test(location.hash) ? 2 : 0)
      : page.startsWith("mapa/") ? 3 : page.startsWith("evaluaciones/") ? 4 : 1;
    [...menu.children].forEach((a,i) => i === index ? a.setAttribute("aria-current","page") : a.removeAttribute("aria-current"));
  }
  activeLink();
  addEventListener("hashchange", activeLink);
  const toggle = button("Menú","menu", () => expand(!menu.classList.contains("open")), "cn-toggle");
  toggle.setAttribute("aria-controls",menu.id);
  function expand(open) {
    menu.classList.toggle("open", open);
    toggle.setAttribute("aria-expanded", String(open));
  }
  expand(false);
  document.addEventListener("click", e => { if (!toggle.contains(e.target)) expand(false); });
  document.addEventListener("focusin", e => { if (!inner.contains(e.target)) expand(false); });
  const search = button("Buscar", "search", () => panel("search"), "cn-search");
  search.append(el("kbd","","Ctrl K"));
  const library = button("Guardados","mark", () => panel("saved"), "cn-library");
  inner.append(logo,menu,search,library,toggle);
  nav.append(inner);
  const previous = $(".nav-bar, .exam-header");
  if (previous) previous.remove();
  const header = $(".site-header");
  if (header && !header.children.length) header.remove();
  document.body.insertBefore(nav, $(":scope > header, :scope > main", document.body));
  const dialog = el("dialog","cn-panel");
  dialog.setAttribute("aria-labelledby","cn-title");
  document.body.append(dialog);
  dialog.addEventListener("click", e => {
    if (e.target === dialog) {
      const r = dialog.getBoundingClientRect();
      if (e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom) dialog.close();
    }
  });
  document.addEventListener("keydown", e => {
    if (e.key === "Escape" && menu.classList.contains("open")) { expand(false); toggle.focus(); }
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
      e.preventDefault();
      if (dialog.open) dialog.close();
      else panel("search");
    }
  });
  const key = "citonauta:saved:v1";
  function saved() {
    try {
      const data = JSON.parse(localStorage.getItem(key) || "[]");
      return Array.isArray(data) ? data.filter(x => typeof x === "string") : [];
    } catch { return []; }
  }
  function save(paths) {
    try {
      if (paths.length) localStorage.setItem(key, JSON.stringify(paths));
      else localStorage.removeItem(key);
      updateButtons();
      return true;
    } catch { return false; }
  }
  let bookmark;
  function updateButtons() {
    const list = saved();
    library.classList.toggle("has-saved", !!list.length);
    if (!bookmark) return;
    const active = list.includes(page);
    const text = active ? "Guardado" : "Guardar";
    $("span",bookmark).textContent = text;
    bookmark.setAttribute("aria-pressed", String(active));
    bookmark.setAttribute("aria-label", active ? "Quitar de guardados" : "Guardar para estudiar");
  }
  if (/^[^/]+\/[^/]+\/(index|unidades\/unidad-\d+)\.html$/.test(page) && $(".page-intro")) {
    bookmark = button("Guardar","mark", () => {
      const items = saved();
      if (!save(items.includes(page) ? items.filter(x => x !== page) : [page,...items])) {
        $("span", bookmark).textContent = "Almacenamiento desactivado";
      }
    }, "cn-bookmark");
    const intro = $(".page-intro");
    const actions = $(".page-actions",intro);
    if (actions) {
      actions.prepend(bookmark);
      if ($(".unit-lesson")) {
        const jump = el("a","btn-link","Empezar lección ↓");
        jump.href = "#resultados";
        actions.prepend(jump);
      }
    } else intro.append(bookmark);
  }
  updateButtons();
  addEventListener("storage", updateButtons);
  const normalize = s => s.normalize("NFD").replace(/[\u0300-\u036f]/g,"").toLowerCase();
  let resources;
  async function getResources() {
    if (resources) return resources;
    const response = await fetch(url("data/learning-audit/banks.json"), {cache:"no-cache"});
    if (!response.ok) throw new Error("Índice no disponible");
    const data = await response.json();
    resources = data.courses.flatMap(course => {
      const entry = {path:course.path,title:course.title,detail:"Asignatura · "+course.units.length+" unidades"};
      return [entry,...course.units.map(u => ({
        title:u.title,detail:course.title+" · Unidad "+u.unit,
        path:course.path.replace(/index\.html$/, "unidades/unidad-"+String(u.unit).padStart(2,"0")+".html")
      }))];
    });
    resources.forEach(item => { item.search = normalize(item.title + " " + item.detail); });
    return resources;
  }

  async function panel(kind) {
    expand(false);
    const browsing = kind === "search";
    const title = el("h2","",browsing ? "Buscar en CitoNauta" : "Guardados");
    title.id = "cn-title";
    const row = el("div","cn-row");
    const close = button("Cerrar","close", () => dialog.close(), "cn-close");
    row.append(title,close);
    dialog.replaceChildren(row);
    const input = el("input","cn-query");
    input.type = "search";
    input.placeholder = "Asignatura o unidad, por ejemplo, Fourier";
    input.setAttribute("aria-label","Buscar asignaturas y unidades");
    if (browsing) dialog.append(input);
    else dialog.append(el("p","","Tus enlaces solo se guardan en este navegador. Puedes quitarlos cuando quieras."));
    const info = el("p","cn-info","Cargando…");
    info.setAttribute("role","status");
    const list = el("div","cn-list");
    dialog.append(info,list);
    dialog.showModal();
    (browsing ? input : close).focus();
    let entries;
    try { entries = await getResources(); }
    catch {
      info.textContent = "No se pudo abrir el índice de estudio.";
      list.append(link("Abrir catálogo","catalogo/index.html","cn-result"));
      return;
    }
    function render() {
      const terms = normalize(input.value).trim().split(/\s+/).filter(Boolean);
      const matches = browsing ? entries.filter(e => terms.every(t => e.search.includes(t)))
        .sort((a,b) => Number(normalize(b.title).includes(terms.join(" "))) - Number(normalize(a.title).includes(terms.join(" "))))
        : saved().map(p => entries.find(e => p === e.path)).filter(Boolean);
      info.textContent = matches.length ? (browsing ? "Resultados · " : "En tu biblioteca · ") + matches.length
        : browsing ? "Sin coincidencias. Prueba con otra palabra." : "Guarda una asignatura o una lección desde su página.";
      list.replaceChildren();
      let count = 0;
      function more() {
        for (const item of matches.slice(count, count+12)) {
          const result = el("div","cn-line");
          const a = link("", item.path, "cn-result");
          a.append(el("strong","",item.title),el("small","",item.detail));
          result.append(a);
          if (!browsing) {
            const remove = button("Quitar "+item.title, "close", () => {
              if (save(saved().filter(x => x !== item.path))) { render(); close.focus(); }
              else info.textContent = "No se ha podido actualizar la biblioteca.";
            }, "cn-close");
            result.append(remove);
          } else result.append(icon("arrow"));
          list.append(result);
        }
        count+=12;
        if (count < matches.length) {
          const next = button("Ver más",null,() => {
            const start = list.children.length-1;
            next.remove(); more();
            $("a",list.children[start]).focus();
          });
          list.append(next);
        }
      }
      more();
      if (!matches.length) list.append(link("Explorar el catálogo", "catalogo/index.html?q="+encodeURIComponent(input.value), "cn-result"));
    }
    render();
    input.oninput = render;
    input.onkeydown = e => {
      const first = $("a", list);
      if (e.key === "Enter") first?.click();
      if (e.key === "ArrowDown") { e.preventDefault(); first?.focus(); }
    };
  }

  function highlightSections() {
    const toc = $(".course-toc");
    if (!toc) return;
    const add = (name,label) => {
      if ($("#"+name) && !$('a[href="#'+name+'"]',toc)) {
        const a = el("a","",label);
        a.href = "#"+name;
        toc.append(a);
      }
    };
    add("glosario","Glosario");
    add("question-bank-entry", "Test");
    const items = [...toc.querySelectorAll('a[href^="#"]')].map(a => [a,document.getElementById(a.hash.slice(1))]).filter(x => x[1]);
    let current, frame = false;
    function update() {
      frame = false;
      const active = items.filter(([,s]) => s.getBoundingClientRect().top <= 180)
        .sort((a,b) => b[1].getBoundingClientRect().top-a[1].getBoundingClientRect().top)[0]?.[0];
      if (active === current) return;
      current?.removeAttribute("aria-current");
      current = active;
      current?.setAttribute("aria-current","location");
      if (current && toc.scrollWidth > toc.clientWidth) toc.scrollLeft = current.offsetLeft-30;
    }
    addEventListener("scroll",() => { if (!frame) { frame = true; requestAnimationFrame(update); } },{passive:true});
    update();
  }
  // The reader and the course overview add their own assessment entry on load.
  if (document.readyState === "complete") highlightSections();
  else addEventListener("DOMContentLoaded", highlightSections, {once:true});
})();

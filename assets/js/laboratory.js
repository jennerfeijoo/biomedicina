/* Aula visual. Data, source excerpts and plotted SVG come from the local Python server. */
(() => {
  "use strict";
  const path = location.pathname.match(/\/([^/]+)\/unidades\/unidad-(\d+)\.html$/);
  const target = document.querySelector("#resultados, .study-opener");
  if (!path || !target) return;
  const key = path[1] + "/" + path[2];
  const el = (tag, cls, text) => {
    const n = document.createElement(tag);
    if (cls) n.className = cls;
    if (text !== undefined) n.textContent = text;
    return n;
  };
  function button(text, fn, cls = "") {
    const b = el("button","vl-btn " + cls,text);
    b.type = "button";
    b.addEventListener("click",fn);
    return b;
  }
  function link(label, url, cls = "") {
    const a = el("a",cls,label);
    a.href = url;
    return a;
  }
  function details(label,...content) {
    const box = el("details","vl-details");
    box.append(el("summary","",label),...content);
    return box;
  }
  function choice(label, options, onChange) {
    const select = el("select","vl-select");
    select.setAttribute("aria-label",label);
    options.forEach((value,i) => select.add(new Option(value,String(i))));
    select.onchange = () => onChange(Number(select.value));
    return select;
  }
  const format = x => Math.abs(x) > 0 && Math.abs(x) < .0001 ?
    x.toExponential(3).replace(".",",") : x.toLocaleString("es-ES",{maximumSignificantDigits:5});
  const group = name => {
    const g = el("div","vl-group");
    g.setAttribute("role","group");
    g.setAttribute("aria-label",name);
    return g;
  };
  const wrapper = el("section","vl-shell");
  wrapper.id = "laboratorio";
  wrapper.setAttribute("aria-labelledby","vl-title");
  const heading = el("div","vl-heading");
  const title = el("h2","","Laboratorio visual");
  title.id = "vl-title";
  const tabs = group("Vistas del laboratorio");
  heading.append(title,tabs);
  const content = el("div","vl-content");
  wrapper.append(heading,content);
  target.before(wrapper);
  const nav = document.querySelector(".course-toc");
  if (nav) nav.querySelector("strong")?.after(link("Laboratorio","#laboratorio"));
  const actions = document.querySelector(".page-intro .page-actions");
  if (actions) actions.prepend(link("Laboratorio ↓","#laboratorio","btn-link secondary vl-jump"));

  const sections = [...document.querySelectorAll(".study-tools")].map(b => b.parentElement);
  function openSection(i) {
    const section = sections[i] || document.getElementById("idea-" + (i+1));
    if (!section) return;
    const h = section.querySelector("h2, h3");
    h.tabIndex = -1;
    h.focus({preventScroll:true});
    section.scrollIntoView({block:"start"});
  }

  let data, displayed, activePlot = 0, selectedCase = 0, selectedTerm = 0, selectedTopic = 0;
  let abort, timer, sweep;
  const stopSweep = () => {
    clearInterval(sweep);
    sweep = null;
    const run = wrapper.querySelector(".vl-sweep");
    if (run) run.textContent = "▶ Recorrer";
  };
  document.addEventListener("visibilitychange",() => { if (document.hidden) stopSweep(); });
  async function get(url, signal) {
    const res = await fetch(url,{signal});
    if (!res.ok) throw new Error(String(res.status));
    return res.json();
  }
  function selectView(view) {
    stopSweep();
    clearTimeout(timer);
    abort?.abort();
    displayed = view;
    for (const b of tabs.children) b.setAttribute("aria-pressed",String(b.dataset.view === view));
    content.replaceChildren();
    if (view === "plot") plotPanel();
    if (view === "map") mapPanel();
    if (view === "case") casePanel();
  }

  async function init() {
    content.textContent = "Preparando el laboratorio…";
    try {
      data = await get("/api/laboratorio?" + new URLSearchParams({key}));
    } catch {
      content.replaceChildren(el("p","","No se pudo cargar el laboratorio local."),button("Reintentar",init));
      return;
    }
    const views = [["map","Mapa de ideas"],["case","Casos"]];
    if (data.models.length) views.unshift(["plot","Simular"]);
    for (const [view,label] of views) {
      const b = button(label,() => selectView(view));
      b.dataset.view = view;
      tabs.append(b);
    }
    selectView(views[0][0]);
    data.topics.forEach((topic,i) => {
      const bar = sections[i]?.querySelector(".study-tools");
      if (!bar) return;
      const jump = button("Mapa de ideas",() => {
        selectedTopic = i;
        selectedTerm = data.terms.findIndex(t => t.counts[i]);
        selectView("map");
        wrapper.scrollIntoView({block:"start"});
        tabs.querySelector('[data-view="map"]').focus({preventScroll:true});
      },"vl-map-link");
      jump.setAttribute("aria-label","Mapa de ideas · " + topic.title);
      bar.append(jump);
    });
    if (location.hash === "#laboratorio") wrapper.scrollIntoView({block:"start"});
  }

  function mapPanel() {
    const {topics,terms} = data;
    const wrap = el("div","vl-map-panel");
    wrap.append(el("h3","","¿Dónde aparece cada idea?"),
      el("p","vl-note","Los números cuentan menciones literales en el título y los párrafos de cada apartado. Elige un término o una columna para explorar la relación."));
    const matrix = el("div","vl-matrix");
    matrix.style.setProperty("--columns",topics.length);
    const selection = el("div","vl-evidence");
    selection.setAttribute("aria-live","polite");
    const cells = [];
    function focusCell(term,topic) {
      selectedTerm = term;
      selectedTopic = topic;
      for (const cell of cells) {
        const picked = cell.t === term && cell.i === topic;
        cell.btn.setAttribute("aria-pressed",String(picked));
        cell.btn.classList.toggle("vl-related",cell.t === term || cell.i === topic);
      }
      const label = topics[topic];
      selection.replaceChildren();
      if (term !== -1) {
        const entry = terms[term];
        selection.append(el("strong","",entry.term),el("p","",entry.definition));
        const paragraph = entry.examples[topic];
        if (paragraph) {
          const quote = el("p");
          const start = paragraph.toLocaleLowerCase("es").indexOf(entry.term.toLocaleLowerCase("es"));
          quote.append(paragraph.slice(0,start),el("mark","",paragraph.slice(start,start+entry.term.length)),
            paragraph.slice(start+entry.term.length));
          selection.append(details("Ver en contexto",quote));
        }
      }
      selection.append(el("span","vl-caption","Apartado " + (topic+1)),
        el("h4","",label.title),el("p","",label.point),
        button("Leer el apartado →",() => openSection(topic),"vl-go"));
    }
    matrix.append(el("span","vl-topic-label","Concepto"));
    topics.forEach(({title},i) => {
      const b = button(String(i+1),() => focusCell(-1,i),"vl-column");
      b.title = title;
      b.setAttribute("aria-label","Apartado " + (i+1) + ". " + title);
      matrix.append(b);
      cells.push({btn:b,t:-1,i});
    });
    const maximum = Math.max(...terms.flatMap(t => t.counts));
    terms.forEach((term,t) => {
      const top = term.counts.indexOf(Math.max(...term.counts));
      const b = button(term.term,() => focusCell(t,top),"vl-term");
      matrix.append(b);
      cells.push({btn:b,t,i:-2});
      term.counts.forEach((n,i) => {
        if (!n) {
          matrix.append(el("span","vl-empty","·"));
          return;
        }
        const cell = button(String(n),() => focusCell(t,i),"vl-count");
        cell.style.setProperty("--heat",String(.18+.82*Math.sqrt(n/maximum)));
        cell.setAttribute("aria-label",term.term+" · "+topics[i].title+" · "+n+" menciones");
        cell.title = topics[i].title;
        matrix.append(cell);
        cells.push({btn:cell,t,i});
      });
    });
    const display = el("div","vl-map");
    const scroller = el("div","vl-scroll");
    scroller.append(matrix);
    display.append(scroller,selection);
    wrap.append(display,el("p","vl-note","Se muestran hasta ocho términos del glosario. Un punto indica que no se encontró la expresión exacta. La frecuencia no mide la importancia de una idea."));
    const exports = el("div","vl-downloads");
    for (const [fmt,label] of [["py","Programa .py"],["svg","Mapa SVG"],["csv","Datos CSV"]]) {
      const file = link(label,"/api/mapa-conceptos?"+new URLSearchParams({key,format:fmt}),"vl-btn");
      file.download = "";
      exports.append(file);
    }
    wrap.append(details("Reproducir el mapa con Python",
      el("p","vl-note","La descarga incluye los recuentos de esta unidad. Puedes volver a dibujar el mapa con Python 3 y su biblioteca estándar."),exports));
    content.append(wrap);
    if (selectedTerm >= 0 && !terms[selectedTerm].counts[selectedTopic]) {
      selectedTopic = terms[selectedTerm].counts.indexOf(Math.max(...terms[selectedTerm].counts));
    }
    focusCell(selectedTerm,selectedTopic);
  }

  function casePanel() {
    const cases = data.cases;
    const select = choice("Caso guiado",cases.map(c => c.title),i => {
      selectedCase = i;
      loadCase();
    });
    select.value = String(selectedCase);
    const panel = el("div","vl-case");
    content.append(select,panel);
    function loadCase() {
      const {stages,title} = cases[selectedCase];
      const route = group("Pasos del caso");
      const card = el("div","vl-case-card");
      card.setAttribute("aria-live","polite");
      const actions = el("div","vl-actions");
      panel.replaceChildren(el("span","vl-caption","Análisis guiado"),el("h3","",title),route,card,actions);
      function show(i) {
        [...route.children].forEach((b,j) => {
          b.setAttribute("aria-pressed",String(i === j));
          b.classList.toggle("vl-past",j<i);
        });
        card.replaceChildren(el("strong","",stages[i].label+" · "+(i+1)+" de "+stages.length),
          el("p","",stages[i].text));
        if (i===0) card.append(el("span","vl-note","Antes de avanzar, identifica qué datos tienes y qué conclusión podrías justificar."));
        const prev = button("← Atrás",() => show(i-1));
        prev.disabled = i === 0;
        const next = i+1 < stages.length
          ? button("Siguiente paso →",() => show(i+1),"vl-go")
          : button("Volver al inicio",() => show(0),"vl-go");
        const restore = actions.contains(document.activeElement);
        actions.replaceChildren(prev,next);
        if (restore) next.focus({preventScroll:true});
      }
      stages.forEach((s,i) => {
        const b = button(String(i+1),() => show(i));
        b.setAttribute("aria-label","Paso "+(i+1)+" · "+s.label);
        route.append(b);
      });
      show(0);
    }
    loadCase();
  }

  function plotPanel() {
    const models = data.models;
    const cfg = models[activePlot];
    if (models.length > 1) {
      const selector = choice("Modelo",models.map(m => m.title),i => { activePlot = i; selectView("plot"); });
      selector.value = String(activePlot);
      content.append(selector);
    }
    const panel = el("div","vl-experiment");
    const control = el("div","vl-control");
    const tag = el("span","vl-caption","Python · Datos simulados");
    const name = el("h3","",cfg.title);
    const question = el("p","vl-question",cfg.question);
    const parameter = el("input");
    parameter.id = "vl-parameter";
    parameter.type = "range";
    parameter.min = cfg.low;
    parameter.max = cfg.high;
    parameter.step = cfg.step;
    parameter.value = cfg.default;
    const label = el("label","",cfg.control);
    label.htmlFor = parameter.id;
    const number = el("output","vl-value",format(cfg.default));
    number.setAttribute("for",parameter.id);
    const range = el("div","vl-range");
    const bounds = el("div","vl-limits");
    bounds.append(el("small","",format(cfg.low)),el("small","",format(cfg.high)));
    range.append(label,number,parameter,bounds);
    let reference = cfg.default, response = null;
    const setRef = button("Fijar referencia",() => { stopSweep(); reference = Number(parameter.value); refresh(); });
    const run = button("▶ Recorrer",() => {
      if (sweep) { stopSweep(); return; }
      run.textContent = "Ⅱ Pausar";
      const n = Math.round((cfg.high-cfg.low)/cfg.step);
      const stride = Math.max(1,Math.ceil(n/35));
      let i = 0;
      parameter.value = cfg.low;
      refresh();
      sweep = setInterval(() => {
        if (visual.getAttribute("aria-busy") === "true") return;
        i = Math.min(n,i+stride);
        parameter.value = Number((cfg.low+i*cfg.step).toFixed(8));
        refresh();
        if (i === n) stopSweep();
      },Math.max(230,Math.round(4500/n)));
    },"vl-sweep");
    const reset = button("Reiniciar",() => {
      stopSweep();
      reference = cfg.default;
      parameter.value = cfg.default;
      refresh();
    });
    const actions = el("div","vl-actions");
    actions.append(run,setRef,reset);
    control.append(tag,name,question,range,actions);
    const visual = el("figure","vl-visual");
    const container = el("div","vl-plot");
    const img = el("img");
    img.width = 640;
    img.height = 314;
    img.alt = cfg.ylabel + " en función de " + cfg.xlabel;
    const mark = el("span","vl-marker");
    mark.hidden = true;
    const position = el("input");
    position.type = "range";
    position.setAttribute("aria-label","Inspeccionar puntos de la curva");
    position.min = 0;
    position.max = 100;
    position.value = 50;
    const readout = el("output","vl-current");
    const legend = el("figcaption","","Calculando la curva…");
    container.append(img,mark);
    visual.append(container,readout,position,legend);
    panel.append(control,visual);
    const formula = el("code","vl-formula",cfg.formula);
    const explain = details("Comprobar mi predicción",formula,el("p","",cfg.explanation));
    if (cfg.source) {
      const src = link(cfg.source[0],cfg.source[1],"vl-source");
      src.target = "_blank";
      src.rel = "noopener noreferrer";
      explain.append(src);
    }
    const code = el("pre");
    code.append(el("code","","import math\n\n" + cfg.code));
    const links = el("div","vl-downloads");
    const values = el("table","vl-data");
    const dataBox = details("Ver tabla de valores",values);
    const downloads = details("Python y descargas",code,
      el("p","vl-note","x representa el eje horizontal y p es el parámetro del control. El programa descargable genera la gráfica y la tabla con Python 3, sin instalar paquetes."),links);
    const message = el("p","vl-error");
    message.setAttribute("role","status");
    content.append(panel,message,explain,dataBox,downloads);
    function inspect(index) {
      if (!response) return;
      position.value = index;
      const [x,y] = response.points[index];
      const label = cfg.xlabel + " = " + format(x) + "  ·  " + cfg.ylabel + " = " + format(y);
      readout.textContent = label;
      position.setAttribute("aria-valuetext",label);
      mark.hidden = false;
      mark.style.left = (92+526*(x-cfg.xmin)/(cfg.xmax-cfg.xmin))/6.4 + "%";
    }
    position.oninput = () => inspect(Number(position.value));
    function pointer(e) {
      if (!response) return;
      const rect = container.getBoundingClientRect();
      const f = ((e.clientX-rect.left)*640/rect.width-92)/526;
      inspect(Math.round(Math.min(1,Math.max(0,f))*(response.points.length-1)));
    }
    container.onclick = pointer;
    container.onpointermove = e => { if (e.pointerType === "mouse") pointer(e); };
    function fillTable() {
      if (!response || !dataBox.open) return;
      values.replaceChildren();
      const head = el("tr");
      for (const header of [cfg.xlabel,cfg.ylabel]) {
        const th = el("th","",header);
        th.scope = "col";
        head.append(th);
      }
      values.append(head);
      for (const [x,y] of response.points) {
        const row = el("tr");
        row.append(el("td","",format(x)),el("td","",format(y)));
        values.append(row);
      }
    }
    dataBox.ontoggle = fillTable;
    function refresh(delay = 0) {
      clearTimeout(timer);
      abort?.abort();
      const controller = new AbortController();
      abort = controller;
      const p = Number(parameter.value);
      number.value = format(p);
      const params = new URLSearchParams({key,model:cfg.id,p,ref:reference});
      visual.setAttribute("aria-busy","true");
      links.replaceChildren();
      message.replaceChildren();
      timer = setTimeout(async () => {
        try {
          const result = await get("/api/grafica?" + params, controller.signal);
          if (controller.signal.aborted || displayed !== "plot") return;
          const frac = Number(position.value) / Number(position.max);
          response = result;
          img.src = "data:image/svg+xml;charset=utf-8," + encodeURIComponent(result.svg);
          position.max = result.points.length-1;
          inspect(Math.round(frac*Number(position.max)));
          legend.textContent = p === reference
            ? "Mueve el primer control para comparar con p = " + format(reference) + "."
            : "Línea continua · ajuste actual. Línea discontinua · referencia " + format(reference) + ".";
          fillTable();
          for (const [format,label] of [["py","Programa .py"],["svg","Gráfica SVG"],["csv","Datos CSV"]]) {
            const a = link(label,"/api/exportar?"+params+"&format="+format,"vl-btn");
            a.download = "";
            links.append(a);
          }
          visual.setAttribute("aria-busy","false");
        } catch {
          if (controller.signal.aborted) return;
          stopSweep();
          message.replaceChildren("No se pudo actualizar la gráfica. ",button("Reintentar",() => refresh()));
          visual.setAttribute("aria-busy","false");
          legend.textContent = "La gráfica no refleja el nuevo ajuste.";
        }
      },delay);
    }
    parameter.oninput = () => { stopSweep(); refresh(75); };
    refresh();
  }
  init();
})();

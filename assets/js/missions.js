/* CitoNauta local — the server owns the exercises, checks and progress. */
(() => {
  "use strict";
  const find = (selector, root = document) => root.querySelector(selector);
  const el = (tag, cls, text) => {
    const n = document.createElement(tag);
    if (cls) n.className = cls;
    if (text !== undefined) n.textContent = text;
    return n;
  };
  const button = (text, fn, cls = "") => {
    const n = el("button", "ms-btn " + cls, text);
    n.type = "button";
    n.onclick = fn;
    return n;
  };
  const link = (text, url, cls = "") => {
    const n = el("a", cls, text);
    n.href = url;
    return n;
  };
  function meter(done,total) {
    const progress = el("progress","ms-meter");
    progress.max = total;
    progress.value = done;
    progress.setAttribute("aria-label", done + " de " + total + " etapas");
    return progress;
  }
  async function request(url, data) {
    const response = await fetch(url, data ? {
      method:"POST", headers:{"Content-Type":"application/json"}, body:JSON.stringify(data)
    } : {});
    if (!response.ok) throw new Error("Error " + response.status);
    return response.json();
  }
  function failed(node, retry) {
    node.replaceChildren(el("p","","No se pudo conectar. Comprueba que CitoNauta siga abierto en este equipo."),
      button("Reintentar",retry));
  }

  const nav = find(".cn-menu");
  const hub = find(".mission-hub");
  if (nav) {
    const entry = link("Misiones","/misiones/");
    nav.append(entry);
    if (hub) {
      find("[aria-current]",nav)?.removeAttribute("aria-current");
      entry.setAttribute("aria-current","page");
    }
  }
  const hero = find(".hero-actions");
  if (hero) {
    const cta = link("Explorar el atlas ↓","#atlas","premium-button");
    const play = link("Mis misiones →","/misiones/","premium-button secondary");
    hero.replaceChildren(cta,play);
    request("/api/mapa").then(({units,last}) => {
      const current = units.find(u => u.key === last);
      if (current && current.done < current.total) {
        play.textContent = "Retomar misión →";
        play.href = current.path + "#mision";
      }
    }).catch(() => {});
  }

  async function dashboard() {
    const list = find("#ms-list");
    try {
      const {units,last} = await request("/api/mapa");
      const done = units.reduce((a,u) => a+u.done,0);
      const total = units.reduce((a,u) => a+u.total,0);
      const current = units.find(u => u.key === last && u.done < u.total)
        || units.find(u => u.started && u.done < u.total)
        || units.find(u => u.model && u.done < u.total) || units[0];
      const resume = link(current.started ? "Continuar →" : "Iniciar una simulación →",
        current.path + (current.started ? "#mision" : "#mision-" + (current.model || 1)), "ms-btn ms-primary");
      find("#ms-resume").replaceChildren(resume, el("small","",current.title));
      find("#ms-score").replaceChildren(el("strong","",done.toLocaleString("es") + " etapas"),
        meter(done,total),el("span","",units.filter(u => u.done === u.total).length + " de " + units.length + " unidades completas"));
      const filter = find("#ms-filter"), group = find("#ms-group");
      const fold = s => s.normalize("NFD").replace(/\p{M}/gu,"").toLowerCase();
      function render() {
        const input = fold(filter.value.trim());
        const results = new Map();
        for (const u of units) {
          if (!fold(u.subject+" "+u.title).includes(input)) continue;
          if (group.value === "graphs" && !u.plots) continue;
          if (group.value === "models" && !u.model) continue;
          if (group.value === "playing" && !(u.started && u.done < u.total)) continue;
          if (group.value === "done" && u.done < u.total) continue;
          if (!results.has(u.subject)) results.set(u.subject,[]);
          results.get(u.subject).push(u);
        }
        list.replaceChildren();
        if (!results.size) {
          list.append(el("p","","Sin resultados con estos filtros."),button("Ver todo",() => {
            filter.value = ""; group.value = "all"; render();
          }));
        }
        for (const [subject,items] of results) {
          const course = el("details","ms-course");
          course.open = results.size < 5 || group.value !== "all";
          const head = el("summary");
          const sum = key => items.reduce((a,u) => a+u[key],0);
          head.append(el("strong","",subject),el("small","",sum("done") + " / " + sum("total") + " etapas"));
          course.append(head);
          for (const u of items) {
            const target = group.value === "graphs" ? "#laboratorio" :
              group.value === "models" ? "#mision-"+u.model : "#mision";
            const row = link("",u.path + target,"ms-row");
            const label = el("div","",u.title);
            if (u.model) label.append(el("span","ms-tag","Simulador"));
            if (u.plots) label.append(el("span","ms-tag","Python"));
            row.append(label,el("small","",u.done + " / " + u.total + "  →"));
            course.append(row);
          }
          list.append(course);
        }
      }
      filter.oninput = group.onchange = render;
      render();
    } catch { failed(list,dashboard); }
  }
  if (hub) { dashboard(); return; }

  const route = location.pathname.match(/\/([^/]+)\/unidades\/unidad-(\d+)\.html$/);
  if (!route) return;
  const key = route[1]+"/"+route[2];
  const unitUrl = "/api/unidad?" + new URLSearchParams({key});
  const modal = el("dialog","ms-window");
  modal.setAttribute("aria-labelledby","ms-title");
  const top = el("div","ms-top");
  const caption = el("span","ms-kicker");
  const close = button("Cerrar ×",() => modal.close(),"ms-quiet");
  top.append(caption,close);
  const stage = el("div","ms-stage");
  const title = el("h2");
  title.id = "ms-title";
  title.tabIndex = -1;
  const body = el("div","ms-body");
  stage.append(title,body);
  modal.append(top,stage);
  document.body.append(modal);
  let unit, version = 0;
  const tools = [...document.querySelectorAll(".study-tools")];
  const badges = [];
  const start = button("Misiones →", () => overview(), "ms-start");
  const strip = el("div","ms-strip");
  function closeMission() {
    version++;
    if (/^#mision/.test(location.hash)) history.replaceState(null,"",location.pathname+location.search);
  }
  modal.addEventListener("close",closeMission);
  modal.addEventListener("cancel",closeMission);

  function frame(tag,heading) {
    caption.textContent = tag;
    title.textContent = heading;
    body.replaceChildren();
    if (!modal.open) modal.showModal();
    modal.scrollTop = 0;
    title.focus({preventScroll:true});
  }
  function update() {
    const count = unit.topics.reduce((a,t) => a+t.passed.length,0);
    const total = unit.topics.reduce((a,t) => a+t.total,0);
    const first = unit.topics.find(t => t.number === unit.last && t.passed.length < t.total)
      || unit.topics.find(t => t.passed.length < t.total);
    start.textContent = count === total ? "Misiones ✓" : "Misiones · " + count + "/" + total;
    for (const [i,t] of unit.topics.entries()) {
      if (!badges[i]) continue;
      badges[i].textContent = (t.passed.length === t.total ? "✓ " : "✦ ") +
        (t.model ? "Simulador" : "Misión " + t.number) + " · " + t.passed.length + "/" + t.total;
    }
    const label = el("div");
    label.append(el("span","ms-kicker","Laboratorio de misiones"),
      el("strong","",first ? first.title : "¡Unidad completada!"),meter(count,total));
    strip.replaceChildren(label,button(first ? (count ? "Continuar →" : "Jugar →") : "Repetir",() => {
      if (first) play(first); else overview();
    },"ms-primary"));
  }
  function overview() {
    version++;
    frame("Misiones de la unidad",unit.title);
    const roadmap = el("div","ms-roadmap");
    for (const t of unit.topics) {
      const row = button("",() => play(t),"ms-path");
      row.append(el("span","ms-num",t.passed.length === t.total ? "✓" : String(t.number).padStart(2,"0")));
      const name = el("div","",t.title);
      if (t.model) name.append(el("span","ms-tag","Simulador"));
      row.append(name,el("small","",t.passed.length + "/" + t.total));
      roadmap.append(row);
    }
    body.append(roadmap,link("Ver todas las asignaturas →","/misiones/","ms-link"));
  }
  function chooseTopicFromHash() {
    const hash = /^#mision(?:-(\d+))?$/.exec(location.hash);
    if (!hash || !unit) return;
    const topic = hash[1] ? unit.topics[Number(hash[1])-1]
      : unit.topics.find(t => t.number === unit.last && t.passed.length < t.total)
        || unit.topics.find(t => t.passed.length < t.total);
    if (topic) play(topic,hash[1] && topic.model ? 0 : undefined); else overview();
  }
  async function init() {
    try {
      unit = await request(unitUrl);
      find(".page-intro .page-actions")?.prepend(start);
      const opener = find(".study-opener");
      if (opener) opener.before(strip);
      for (const [i,bar] of tools.entries()) {
        const topic = unit.topics[i];
        if (!topic) continue;
        const badge = button("",() => play(topic),"ms-badge");
        badges.push(badge);
        bar.prepend(badge);
      }
      update();
      chooseTopicFromHash();
      addEventListener("hashchange",chooseTopicFromHash);
    } catch {
      const warning = el("div","ms-warning");
      find(".page-intro").after(warning);
      failed(warning,() => location.reload());
    }
  }
  init();

  function decision(card, zone, onChange) {
    const picks = [];
    const choices = el("div","ms-decisions");
    const options = card.choices.map((text,i) => {
      const btn = button(text,() => {
        picks[0] = i;
        options.forEach((option,j) => option.setAttribute("aria-pressed",String(j === i)));
        onChange(true);
      },"ms-option");
      btn.setAttribute("aria-pressed","false");
      choices.append(btn);
      return btn;
    });
    zone.append(choices);
    onChange(false);
    return {picks, mark(result) {
      options[picks[0]].classList.add(result.correct ? "ms-ok" : "ms-wrong");
      if (result.correct) choices.inert = true;
    }};
  }

  function assignment(card, zone, onChange) {
    const n = card.choices.length;
    const picks = Array(n).fill(null);
    const slots = [];
    let cursor = 0, marks = [], frozen = false;
    const grid = el("div",card.kind === "gaps" ? "ms-fragment" : "ms-targets");
    function select(i) {
      if (frozen) return;
      cursor = i;
      marks = [];
      picks[i] = null;
      paint();
    }
    for (let i=0; i<n; i++) {
      const slot = button("",() => select(i),"ms-slot");
      if (card.chunks) grid.append(card.chunks[i],slot);
      else {
        const row = el("div","ms-pair");
        row.append(el("span","ms-num",i+1));
        if (card.left) row.append(el("span","",card.left[i]));
        row.append(slot);
        grid.append(row);
      }
      slots.push(slot);
    }
    if (card.chunks) grid.append(card.chunks[n]);
    const choices = el("div","ms-choices");
    const help = el("small","ms-help");
    help.setAttribute("role","status");
    const options = card.choices.map((text,i) => {
      const btn = button(text,() => {
        if (cursor === -1 || frozen || picks.includes(i)) return;
        picks[cursor] = i;
        marks = [];
        cursor = picks.indexOf(null);
        paint();
        if (cursor === -1) find(".ms-check",body).focus({preventScroll:true});
        else options.find(o => !o.disabled)?.focus({preventScroll:true});
      },"ms-option");
      choices.append(btn);
      return btn;
    });
    function paint() {
      slots.forEach((slot,i) => {
        const text = picks[i] === null ? "Hueco " + (i+1) : card.choices[picks[i]];
        slot.textContent = (marks[i] === true ? "✓ " : marks[i] === false ? "× " : "") + text;
        slot.disabled = frozen;
        slot.setAttribute("aria-pressed",String(i === cursor));
        slot.classList.toggle("ms-ok",marks[i] === true);
        slot.classList.toggle("ms-wrong",marks[i] === false);
      });
      options.forEach((o,i) => { o.disabled = frozen || picks.includes(i); });
      help.textContent = frozen ? "" : cursor === -1 ? "Puedes tocar una respuesta para cambiarla."
        : "Elige la tarjeta para el hueco " + (cursor+1) + " o selecciona otro hueco.";
      choices.hidden = frozen;
      onChange(!picks.includes(null));
    }
    zone.append(grid,help,choices);
    paint();
    return {picks, mark(result) { marks = result.matches; frozen = result.correct; paint(); }};
  }

  async function play(topic, step) {
    if (step === undefined) {
      step = 0;
      while (topic.passed.includes(step)) step++;
      if (step === topic.total) step = 0;
    }
    const token = ++version;
    const args = {key,topic:topic.number,step};
    frame("Clase " + topic.number + " · Etapa " + (step+1) + "/" + topic.total,topic.title);
    const rail = el("div","ms-rail");
    for (let i=0;i<topic.total;i++) {
      const segment = button((topic.passed.includes(i) ? "✓ " : "") + (i+1),() => play(topic,i),
        (i === step ? "current " : "") + (topic.passed.includes(i) ? "passed" : ""));
      segment.setAttribute("aria-label","Etapa " + (i+1));
      rail.append(segment);
    }
    body.append(rail);
    let card;
    try {
      card = await request("/api/mision?" + new URLSearchParams(args));
    } catch {
      if (token === version) failed(body,() => play(topic,step));
      return;
    }
    if (token !== version) return;
    body.append(el("h3","ms-objective",card.title));
    if (card.context) body.append(el("p","ms-context",card.context));
    body.append(el("p","ms-prompt",card.prompt));
    const board = el("div","ms-board");
    const feedback = el("div","ms-feedback");
    feedback.tabIndex = -1;
    feedback.setAttribute("role","status");
    const controls = el("div","ms-controls");
    const check = button("Comprobar",submit,"ms-check ms-primary");
    const hint = button("Pista",() => {
      feedback.textContent = card.hint;
      feedback.focus();
    });
    const map = button("Ver misiones",overview,"ms-quiet");
    controls.append(map,hint,check);
    body.append(board,feedback,controls);
    const ready = complete => { check.disabled = !complete; };
    const game = card.kind === "model" ? simulation(card,board)
      : card.kind === "case" ? decision(card,board,ready) : assignment(card,board,ready);
    let busy = false;
    async function submit() {
      if (busy) return;
      busy = true;
      check.disabled = true;
      board.inert = true;
      try {
        const result = await request("/api/resolver",{...args,picks:game.picks});
        if (result.correct && !topic.passed.includes(step)) topic.passed.push(step);
        unit.last = topic.number;
        update();
        if (token !== version) return;
        game.mark(result);
        feedback.replaceChildren();
        if (result.correct) {
          feedback.classList.add("ms-success");
          feedback.append(el("strong","","✓ Etapa superada"), el("p","",result.why));
          const end = step+1 === topic.total;
          const next = button(end ? "Ver resultado →" : "Siguiente etapa →",() => {
            if (end) finish(topic);
            else play(topic,step+1);
          },"ms-primary");
          controls.replaceChildren(map,next);
          for (const [i,segment] of [...rail.children].entries()) {
            if (i === step) segment.classList.add("passed");
          }
        } else {
          const correct = result.matches.filter(Boolean).length;
          feedback.append(el("strong","",card.model ? "Todavía no se cumple el objetivo." :
            card.kind === "case" ? "Revisa las condiciones del caso. Esa opción pertenece a otro ejemplo." :
            correct + " de " + result.matches.length + " en su lugar. Toca una respuesta marcada con × para cambiarla."));
          if (result.clue) {
            const clue = result.clue;
            const reveal = button("Mostrar una ayuda más", () => {
              reveal.replaceWith(el("p","",card.model ? "Prueba el valor " + clue.value :
                card.kind === "case" ? "Compara el caso con esta opción. " + card.choices[clue.value] :
                "En el hueco " + (clue.index+1) + " encaja «" + card.choices[clue.value] + "»."));
            },"ms-quiet");
            feedback.append(reveal);
          }
          check.textContent = "Reintentar";
        }
        feedback.focus();
      } catch {
        feedback.textContent = "No se guardó la respuesta. Vuelve a intentarlo cuando se restablezca la conexión.";
      } finally {
        board.inert = false;
        busy = false;
        check.disabled = false;
      }
    }
  }

  function finish(topic) {
    const missing = unit.topics.filter(t => t.passed.length < t.total);
    const next = missing.find(t => t.number >= topic.number) || missing[0];
    const complete = topic.passed.length === topic.total;
    frame("Registro de la misión",!next ? "¡Unidad completada!" : complete ? "¡Misión completada!" : "Quedan etapas por explorar");
    body.append(el("p","ms-context",topic.title),meter(topic.passed.length,topic.total),
      el("p","",topic.passed.length + " de " + topic.total + " etapas superadas. Progreso guardado en este equipo."));
    const controls = el("div","ms-controls");
    controls.append(button("Volver a la clase",() => modal.close()),button("Ver misiones",overview));
    if (next) controls.append(button(next === topic ? "Completar misión →" : "Siguiente misión →",() => play(next),"ms-primary"));
    else controls.append(link("Más asignaturas →","/misiones/","ms-btn ms-primary"));
    body.append(controls);
  }

  function simulation(card, zone) {
    const picks = [card.initial];
    const svgNS = "http://www.w3.org/2000/svg";
    const view = document.createElementNS(svgNS,"svg");
    view.setAttribute("viewBox","0 0 480 178");
    view.setAttribute("aria-hidden","true");
    const cyan = "#5bf4d2", orange = "#ffb471", dim = "#3e627d";
    function draw(tag,props,text) {
      const n = document.createElementNS(svgNS,tag);
      for (const [k,v] of Object.entries(props)) n.setAttribute(k,v);
      if (text !== undefined) n.textContent = text;
      view.append(n);
    }
    const rect = (x,y,width,height,fill) => draw("rect",{x,y,width,height,fill,rx:3});
    const line = (x1,y1,x2,y2,stroke,w=2) => draw("line",{x1,y1,x2,y2,stroke,"stroke-width":w,"stroke-linecap":"round"});
    const dot = (cx,cy,r,fill) => draw("circle",{cx,cy,r,fill});
    const text = (x,y,t,fill="#ecf8ff") => draw("text",{x,y,fill,"text-anchor":"middle","font-size":15},t);
    const output = el("output","ms-readout");
    const display = el("div","ms-display");
    display.append(view,output);
    const controls = el("div","ms-slider");
    const label = el("label");
    label.htmlFor = "ms-adjust";
    const slider = el("input");
    slider.id = label.htmlFor;
    slider.type = "range";
    slider.min = card.low;
    slider.max = card.high;
    slider.value = picks[0];
    slider.oninput = () => render(Number(slider.value));
    if (card.model === "bits") {
      for (const weight of [8,4,2,1]) {
        controls.append(button("",() => render(picks[0] ^ weight)));
      }
    } else controls.append(label,slider);
    zone.append(display,controls);
    function render(v) {
      picks[0] = v;
      label.textContent = card.label + " · " + v;
      view.replaceChildren();
      switch (card.model) {
        case "line":
          line(55,150,445,150,dim); line(55,150,55,10,dim);
          line(55,150-5*v,400,50-5*v,cyan,4);
          dot(262,65,10,orange); dot(262,90-5*v,6,cyan);
          text(365,85,"Meta (6, 17)",orange);
          text(260,171,"x = 6");
          output.value = "y = 2 × 6 + " + v + " = " + (12+v);
          break;
        case "flow": {
          const balance = 7-v;
          rect(129,30,222,128,dim); rect(134,25,212,128,"#0a1a2c");
          rect(134,103-6*balance,212,50+6*balance,"#1d9fa1");
          line(42,41,173,41,cyan,8); line(173,41,173,77,cyan,8);
          line(310,130,440,130,orange,3+v);
          text(75,24,"+7 L/min",cyan); text(415,110,"−"+v+" L/min",orange);
          text(240,144,"1 min");
          output.value = "Cambio neto  " + (balance>0?"+":"") + balance + " L/min";
          break;
        }
        case "sampling": {
          const y = t => 83-53*Math.sin(6*Math.PI*t);
          for (let i=0;i<200;i++) line(40+2*i,y(i/200),42+2*i,y((i+1)/200),dim,3);
          for (let i=0;i<v;i++) {
            const x = 40+400*i/v;
            if (i) line(x-400/v,y((i-1)/v),x,y(i/v),cyan);
            dot(x,y(i/v),5,orange);
          }
          text(240,166,"1 s · 3 ciclos");
          output.value = v+" muestras en un segundo";
          break;
        }
        case "lever": {
          const slope = (8*v-24)/145;
          const y = x => 84+(x-240)*slope;
          draw("polygon",{points:"240,84 211,145 269,145",fill:dim});
          line(36,y(36),444,y(444),cyan,7);
          for (let i=-8;i<=8;i++) dot(240+24*i,y(240+24*i),2,"#001c28");
          for (const [d,f] of [[-4,6],[v,8]]) {
            const x = 240+d*24;
            line(x,y(x)-5,x,y(x)-30,orange,4);
            text(x,y(x)-39,f+" N",orange);
          }
          text(240,166,"Eje");
          output.value = "Izquierda 24 N·m  /  Derecha "+(8*v)+" N·m";
          break;
        }
        case "bits":
          [...controls.children].forEach((btn,i) => {
            const weight = 8>>i, active = Boolean(weight & v);
            btn.setAttribute("aria-pressed",String(active));
            btn.textContent = weight + " → " + Number(active);
            const x = 96+96*i;
            dot(x,80,32,active ? cyan : dim);
            text(x,85,Number(active),"#031926");
            text(x,145,weight);
          });
          output.value = "Valor decimal  " + v;
          break;
        case "pixels":
          for (let i=0;i<20;i++) for (let j=0;j<6;j++) {
            rect(41+i*20,22+20*j,18,18,i<v?(j%2?cyan:"#45c4bd"):dim);
          }
          text(240,166,"20 píxeles · 10 mm");
          output.value = "Banda seleccionada  " + (v*.5).toLocaleString("es") + " mm";
          break;
        case "mean":
          [2,4,6,v].forEach((n,i) => {
            rect(75+i*90,148-n*10,60,n*10,i===3?orange:cyan);
            text(105+i*90,141-10*n,n);
          });
          line(48,148-(12+v)*2.5,435,148-(12+v)*2.5,"#fff");
          output.value = "Media = (" + (12+v) + " / 4) = " + ((12+v)/4).toLocaleString("es");
          break;
        case "surface":
          for (let k=0;k<v;k++) for (let i=0;i<v;i++) for (let j=0;j<v;j++) {
            const side = Math.min(115,410/v)/v;
            rect(240+(i-v/2)*side+(k-(v-1)/2)*(side*v+7),85+(j-v/2)*side,side-2,side-2,k%2 ? orange:cyan);
          }
          text(240,169,v+" capas");
          output.value = v**3 + " cubitos · Área total " + 6*v + " u²";
          break;
      }
    }
    render(picks[0]);
    return {picks, mark(result) { if (result.correct) controls.inert = true; }};
  }
})();

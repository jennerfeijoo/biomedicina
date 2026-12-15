/* Optional study sessions built from the current lesson. No accounts,
 * remote requests, timers or persistent results. */
(() => {
  "use strict";
  if (typeof HTMLDialogElement === "undefined") return;
  const one = (selector, root = document) => root.querySelector(selector);
  const all = (selector, root = document) => [...root.querySelectorAll(selector)];
  const node = (tag, cls, text) => {
    const n = document.createElement(tag);
    if (cls) n.className = cls;
    if (text) n.textContent = text;
    return n;
  };
  function button(label, fn, cls = "") {
    const btn = node("button", "study-btn " + cls, label);
    btn.type = "button";
    btn.onclick = fn;
    return btn;
  }
  function shuffle(items) {
    const shuffled = items.slice();
    for (let i = shuffled.length - 1; i > 0; i--) {
      const j = Math.floor(Math.random() * (i + 1));
      [shuffled[i], shuffled[j]] = [shuffled[j], shuffled[i]];
    }
    return shuffled;
  }
  const clean = text => text.replace(/^\d+[.)]\s*/, "").trim();
  const fold = text => text.trim().toLocaleLowerCase("es");
  const content = el => el?.textContent.trim() || "";
  const glossary = all(".advanced-glossary li").map(li => ({
    term: content(one("strong", li)), meaning: content(one("p", li))
  })).filter(item => item.term && item.meaning);
  const recall = all("#autoevaluacion details.answer-panel").map(panel => ({
    type: "recall", title: clean(content(one("summary", panel))), answer: all("p", panel)
  })).filter(item => item.title && item.answer.length);
  const mistakes = all(".common-errors li").map(li => ({
    type: "mistake", title: content(one("strong", li)), answer: all("p", li)
  })).filter(item => item.title && item.answer.length);
  const cases = all(".advanced-worked-example").map(example => {
    const situation = one(":scope > p", example);
    const steps = all(".case-steps > li", example);
    const answer = [...example.children].filter(n => n !== situation && !n.matches("h3, .case-steps") &&
      !n.nextElementSibling?.matches(".case-steps"));
    return { type: "case", example, title: content(one("h3", example)), situation, steps, answer };
  }).filter(item => item.situation && (item.answer.length || item.steps.length));
  const authored = one("main[data-authored-unit]");
  const sections = authored
    ? all(":scope > section.section", authored).filter(s => /^(?:\d+\.|Introducción|Aplicaciones)/.test(content(one("h2",s))))
    : all(".advanced-theory-section");
  if (!sections.length || !glossary.length || !recall.length) return;

  // Match whole terms in prose, preferring long expressions. Never edit links,
  // MathJax nodes, captions, headings, exponents or code.
  const dictionary = new Map(glossary.map(item => [fold(item.term), item]));
  const escape = s => s.replace(/[.*+?^$(){}|[\]\\]/g, "\\$&");
  const terms = glossary.filter(item => item.term.length >= 3)
    .map(item => escape(item.term)).sort((a,b) => b.length - a.length);
  const pattern = new RegExp("(?<![\\p{L}\\p{N}_])(?:" + terms.join("|") + ")(?![\\p{L}\\p{N}_])", "giu");
  function annotate(p, found) {
    for (const text of [...p.childNodes]) {
      if (text.nodeType !== Node.TEXT_NODE || /\\[\[(]|\$/.test(text.data)) continue;
      const fragment = document.createDocumentFragment();
      let end = 0;
      for (const match of text.data.matchAll(pattern)) {
        const item = dictionary.get(fold(match[0]));
        if (!item || found.has(item) || found.size >= 6) continue;
        found.add(item);
        const trigger = button(match[0], () => define(trigger, item), "study-term");
        trigger.setAttribute("aria-expanded", "false");
        fragment.append(text.data.slice(end, match.index), trigger);
        end = match.index + match[0].length;
      }
      if (end) {
        fragment.append(text.data.slice(end));
        text.replaceWith(fragment);
      }
    }
  }
  let definition;
  function hideDefinition() {
    if (!definition) return;
    definition.trigger.setAttribute("aria-expanded", "false");
    definition.box.remove();
    definition = null;
  }
  function define(trigger, item) {
    const alreadyOpen = definition?.trigger === trigger;
    hideDefinition();
    if (alreadyOpen) return;
    const box = node("span", "study-meaning");
    box.setAttribute("role", "status");
    trigger.after(box);
    box.append(" (" + item.meaning + ")");
    trigger.setAttribute("aria-expanded", "true");
    definition = {trigger, box};
  }
  document.addEventListener("keydown", event => {
    if (event.key === "Escape" && definition) {
      event.preventDefault();
      hideDefinition();
    }
  });

  // Preserve the author-supplied question / answer pairing. Prefer shared
  // vocabulary or exact prompts instead of inventing new scientific claims.
  const words = s => new Set(fold(s).match(/[\p{L}]{5,}/gu) || []);
  const overlap = (a,b) => [...a].filter(word => b.has(word)).length;
  // Split long paragraphs only at sentence boundaries. Preserve the wording,
  // keep a short ending with its context, and leave rich text untouched.
  const sentences = typeof Intl.Segmenter === "function"
    ? new Intl.Segmenter("es", {granularity:"sentence"}) : null;
  function readingSteps(p) {
    const text = content(p);
    if (!sentences || p.children.length || text.length <= 440 || /\\[\[(]|\$/.test(text)) {
      return [p.cloneNode(true)];
    }
    const parts = [];
    let chunk = "";
    for (const {segment,index} of sentences.segment(text)) {
      if (chunk.length >= 180 && chunk.length + segment.length > 360 && text.length - index > 115) {
        parts.push(node("p","",chunk.trim()));
        chunk = "";
      }
      chunk += segment;
    }
    if (chunk.trim()) parts.push(node("p","",chunk.trim()));
    return parts;
  }
  const used = new Set();
  const topics = sections.map((section, index) => {
    const heading = one(authored ? "h2" : "h3", section);
    const title = clean(content(heading));
    const paragraphs = all(":scope > p:not(.eyebrow)", section);
    const found = new Set();
    const keys = words(title);
    const body = words(paragraphs.map(content).join(" "));
    const direct = all(".study-prediction summary", section).map(content);
    const ranked = recall.filter(item => !used.has(item)).map(item => {
      const vocabulary = words(item.title + " " + item.answer.map(content).join(" "));
      const score = (direct.includes(item.title) ? 1000 : 0) + 5 * overlap(keys, vocabulary) + overlap(body, vocabulary);
      return { item, score };
    }).sort((a,b) => b.score - a.score);
    const question = ranked[0]?.item || recall[index % recall.length];
    used.add(question);
    // Keep snapshots free of interactive definitions.
    const pages = paragraphs.flatMap(readingSteps);
    paragraphs.forEach(p => annotate(p, found));
    return { section, heading, title, pages, question, terms: [...found] };
  });
  const panel = node("dialog", "study-panel");
  panel.setAttribute("aria-labelledby","study-title");
  const header = node("div","study-head");
  const label = node("div","study-kicker");
  const close = button("Cerrar ×", () => panel.close(), "study-close");
  const bar = node("progress","study-progress");
  bar.setAttribute("aria-label","Progreso en esta ronda");
  header.append(label,close,bar);
  const stage = node("div","study-stage");
  const title = node("h2");
  title.id = "study-title";
  title.tabIndex = -1;
  const body = node("div","study-body");
  const actions = node("div","study-actions");
  stage.append(title,body,actions);
  panel.append(header,stage);
  document.body.append(panel);
  panel.addEventListener("close", hideDefinition);
  function frame(name, heading, position, total) {
    hideDefinition();
    label.textContent = name + "  ·  " + position + " de " + total;
    bar.max = total;
    bar.value = position;
    title.textContent = heading;
    body.replaceChildren();
    actions.replaceChildren();
    if (!panel.open) panel.showModal();
    panel.scrollTop = 0;
    title.focus({preventScroll:true});
  }
  const main = (text, fn) => button(text, fn, "study-primary");
  const copy = items => {
    for (const item of items) {
      const clone = item.cloneNode(true);
      clone.removeAttribute("id");
      all("[id]", clone).forEach(n => n.removeAttribute("id"));
      body.append(clone);
    }
  };
  function tip(text, container = body) {
    const p = node("p","study-tip",text);
    container.append(p);
    return p;
  }
  function explain(topic, page = 0) {
    const index = topics.indexOf(topic);
    const {pages} = topic;
    if (!pages.length) return practice(index);
    frame("Idea " + (index + 1) + " de " + topics.length, topic.title, page+1, pages.length);
    const paragraph = pages[page].cloneNode(true);
    paragraph.className = "study-reading";
    annotate(paragraph, new Set());
    body.append(paragraph);
    if (one(".study-term",paragraph)) tip("Toca las palabras subrayadas para descubrir qué significan.");
    const points = one(":scope > h4 + ul",topic.section);
    if (points && page+1 === pages.length) {
      const digest = node("details","study-prediction");
      digest.append(node("summary","","Recuerda lo esencial"),points.cloneNode(true));
      body.append(digest);
    }
    const source = button("Ver en la lección", () => {
      panel.close();
      topic.heading.tabIndex = -1;
      topic.heading.focus({preventScroll:true});
      topic.section.scrollIntoView({block:"start"});
    });
    actions.append(source);
    if (page) actions.append(button("Atrás", () => explain(topic,page-1)));
    if (page+1 < pages.length) actions.append(main("Siguiente paso →", () => explain(topic,page+1)));
    else actions.append(main("Probar lo aprendido →", () => practice(index)));
  }
  function concept(item) {
    return {type:"concept", title:"¿Qué concepto se esconde aquí?", item};
  }
  function practice(i) {
    const topic = topics[i];
    const cards = topic.terms.length ? [concept(topic.terms[0]),topic.question] : [topic.question];
    round(cards,topics[i+1]);
  }

  function round(cards, nextTopic) {
    const review = [];
    let i = 0;
    const names = {concept:"Concepto oculto",recall:"Pregunta abierta",case:"Resuelve el caso",mistake:"Caza el error"};
    function advance(revisit) {
      if (revisit) review.push(cards[i]);
      i++;
      if (i < cards.length) show();
      else {
        frame("Ronda completa", review.length ? "Ya sabes qué repasar" : "¡Ronda completada!",i,i);
        tip(review.length
          ? "Has dejado " + review.length + " de " + i + " para otra vuelta. Puedes centrarte en esas tarjetas."
          : "Intenta explicar lo que acabas de aprender a alguien que empieza hoy.");
        actions.append(button("Volver a la unidad", () => panel.close()));
        if (nextTopic) actions.append(button("Siguiente idea →", () => explain(nextTopic)));
        if (review.length) actions.append(main("Repasar (" + review.length + ")", () => round(review,nextTopic)));
        else if (!nextTopic) actions.append(main("Otra ronda", menu));
      }
    }
    function show() {
      const card = cards[i];
      frame(names[card.type],card.title,i+1,cards.length);
      if (card.type === "concept") match(card.item,advance);
      else openQuestion(card,advance);
    }
    show();
  }

  function match(item, advance) {
    body.append(node("p","study-reading",item.meaning));
    const grid = node("div","study-grid");
    const result = node("div","study-feedback");
    result.setAttribute("role","status");
    body.append(grid,result);
    const alternatives = shuffle([...dictionary.values()]).filter(other =>
      fold(other.term) !== fold(item.term) && fold(other.meaning) !== fold(item.meaning)
    ).slice(0,3);
    const choices = shuffle([item,...alternatives]);
    let assisted = false;
    for (const choice of choices) {
      const pick = button(choice.term, () => {
        for (const btn of grid.children) btn.disabled = true;
        const correct = choice === item;
        grid.children[choices.indexOf(item)].classList.add("is-right");
        result.append(node("strong","", correct ? "¡Exacto! " + item.term : "La respuesta es «" + item.term + "»."));
        if (!correct) {
          pick.classList.add("is-wrong");
          result.append(node("p","",choice.term + " — " + choice.meaning));
        }
        const again = !correct || assisted;
        if (again) tip("Volverá a aparecer si eliges repasar al final.",result);
        const next = main("Continuar →", () => advance(again));
        actions.replaceChildren(next);
        next.focus({preventScroll:true});
      },"study-choice");
      grid.append(pick);
    }
    const hint = button("Una pista", () => {
      assisted = true;
      hint.disabled = true;
      result.textContent = "Empieza por «" + item.term[0] + "».";
      if (alternatives.length >= 2) {
        const eliminate = grid.children[choices.indexOf(alternatives[0])];
        eliminate.disabled = true;
        eliminate.classList.add("is-out");
      }
      one("button:enabled",grid).focus({preventScroll:true});
    });
    actions.append(hint);
  }

  function openQuestion(card, advance) {
    const scenario = card.type === "case";
    if (scenario) copy([card.situation]);
    tip(scenario ? "Haz una predicción. ¿Qué comprobarías primero?"
      : card.type === "mistake" ? "Hay un error en esta idea. ¿Cómo la corregirías?"
      : "Explícalo en voz alta o anota tu respuesta antes de comparar.");
    const note = node("textarea","study-note");
    note.placeholder = "Mi razonamiento (opcional)";
    note.setAttribute("aria-label",note.placeholder);
    note.rows = 2;
    note.autocomplete = "off";
    body.append(note);
    tip("Tu nota se descarta al cambiar de tarjeta.");
    if (scenario && card.steps.length) {
      let step = 0;
      const steps = node("ol","study-steps");
      body.append(steps);
      const reveal = button("Ver primera pista", () => {
        steps.append(card.steps[step++].cloneNode(true));
        reveal.textContent = step === card.steps.length ? "Sin más pistas" : "Otra pista";
        reveal.disabled = step === card.steps.length;
        steps.lastChild.tabIndex = -1;
        steps.lastChild.focus();
      });
      actions.append(reveal);
    }
    const revealLabel = scenario ? (card.steps.length ? "Resolver paso a paso" : "Ver solución") : "Comparar respuesta";
    actions.append(main(revealLabel, () => {
      if (scenario) one(".study-steps",body)?.remove();
      const solution = node("h3","study-solution",card.type === "mistake" ? "Cómo corregirlo" : "Comprueba tu razonamiento");
      solution.tabIndex = -1;
      body.append(solution);
      if (scenario && card.steps.length) {
        const steps = node("ol","study-steps");
        for (const step of card.steps) steps.append(step.cloneNode(true));
        body.append(steps);
      }
      copy(card.answer);
      actions.replaceChildren(button("Quiero repasarlo", () => advance(true)),main("Lo entendí →", () => advance(false)));
      solution.focus();
    }));
  }

  function menu() {
    frame("Modo reto", "¿Cómo quieres practicar?",1,1);
    label.textContent = "Modo reto";
    bar.value = 0;
    tip(content(one(".page-intro h1")));
    const grid = node("div","study-grid");
    const options = [
      ["Concepto oculto","Adivina el término con cuatro opciones.",glossary.map(concept)],
      ["Resuelve el caso","Haz una predicción y comprueba los pasos.",cases],
      ["Caza el error","Busca la trampa y reformula la idea.",mistakes],
      ["Pregunta abierta","Contrasta tu respuesta con la de la unidad.",recall]
    ];
    for (const [name,text,cards] of options) {
      if (!cards.length) continue;
      const count = Math.min(6,cards.length);
      const entry = button(name, () => round(shuffle(cards).slice(0,count)),"study-choice");
      entry.append(node("small","",text),node("span","study-count",count + (count === 1 ? " tarjeta →" : " tarjetas →")));
      grid.append(entry);
    }
    body.append(grid);
    actions.append(main("Leer paso a paso →", () => explain(topics[0])));
  }

  const intro = one(".page-intro .page-actions") || one(".page-intro");
  const start = button("Modo reto", menu, "study-launch");
  if (one('a[href="#resultados"]',intro)) one('a[href="#resultados"]',intro).after(start);
  else intro.prepend(start);
  for (const [i,topic] of topics.entries()) {
    const controls = node("div","study-tools");
    const read = button("Paso a paso",() => explain(topic));
    const test = button("Reto rápido →",() => practice(i));
    read.setAttribute("aria-label","Paso a paso · " + topic.title);
    test.setAttribute("aria-label","Reto rápido · " + topic.title);
    controls.append(read,test);
    const anchor = topic.heading.closest(".section-header") || topic.heading;
    anchor.after(controls);
  }
  for (const card of cases) {
    const tryCase = button(card.steps.length ? "Intentarlo con pistas →" : "Resolver el caso →", () => round([card]));
    one("h3",card.example).after(tryCase);
  }
})();

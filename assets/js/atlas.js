(() => {
  "use strict";
  const root = document.querySelector("#atlas");
  if (!root) return;
  const scenes = [...root.querySelectorAll("[data-atlas-scene]")];
  const selectors = [...root.querySelectorAll("[data-atlas-select]")];
  const hero = document.querySelector("#hero-atlas-panel");
  const heroPins = [...document.querySelectorAll(".specimen .pin[href^='#atlas-']")];
  const views = new Map();
  let activeHeroPin = null;

  // Keep the original details and anchors as the no-script fallback.
  // Enhanced mode has one readout immediately beside/below the image.
  for (const scene of scenes) {
    const topics = scene.querySelector(".atlas-topics");
    const items = [...topics.querySelectorAll("details.atlas-topic")];
    const controls = document.createElement("div");
    controls.className = "atlas-topic-controls";
    controls.setAttribute("role", "group");
    controls.setAttribute("aria-label", "Puntos del escenario");
    const readout = document.createElement("div");
    readout.className = "atlas-readout";
    readout.id = scene.id + "-readout";
    readout.setAttribute("aria-live", "polite");
    const buttons = new Map();
    for (const item of items) {
      const button = document.createElement("button");
      button.type = "button";
      button.className = "atlas-topic-button";
      button.textContent = item.querySelector("summary").textContent.trim().replace(/^(\d+)\s*/, "$1 · ");
      button.setAttribute("aria-controls", readout.id);
      button.setAttribute("aria-pressed", "false");
      button.addEventListener("click", () => selectTopic(scene, item));
      controls.append(button);
      buttons.set(item, button);
      item.hidden = true;
    }
    topics.prepend(controls, readout);
    const pins = [...scene.querySelectorAll(".atlas-point")];
    pins.forEach(pin => pin.setAttribute("aria-controls", readout.id));
    views.set(scene, {items, readout, buttons, pins, active: null});
  }

  function copyTopic(target, item) {
    const heading = document.createElement("h4");
    heading.textContent = item.querySelector("summary").textContent.trim().replace(/^\d+\s*/, "");
    target.replaceChildren(heading, ...[...item.querySelectorAll(":scope > p, :scope > ul")].map(node => node.cloneNode(true)));
  }

  function selectScene(scene) {
    scenes.forEach(s => { s.hidden = s !== scene; });
    selectors.forEach(a => {
      if (a.dataset.atlasSelect === scene.dataset.atlasScene) a.setAttribute("aria-current", "true");
      else a.removeAttribute("aria-current");
    });
  }

  function selectTopic(scene, item) {
    const view = views.get(scene);
    if (!view || !view.items.includes(item)) return;
    if (view.active !== item) copyTopic(view.readout, item);
    view.active = item;
    for (const [topic, button] of view.buttons) button.setAttribute("aria-pressed", String(topic === item));
    view.pins.forEach(pin => {
      if (pin.getAttribute("href") === "#" + item.id) pin.setAttribute("aria-current", "true");
      else pin.removeAttribute("aria-current");
    });
  }

  function show(target) {
    const scene = target?.closest("[data-atlas-scene]");
    if (!scene || !root.contains(scene)) return false;
    selectScene(scene);
    const view = views.get(scene);
    selectTopic(scene, view.items.includes(target) ? target : view.active || view.items[0]);
    return true;
  }

  function closeHero(restoreFocus = false) {
    if (!hero) return;
    hero.hidden = true;
    heroPins.forEach(pin => pin.setAttribute("aria-expanded", "false"));
    if (restoreFocus && activeHeroPin) activeHeroPin.focus({preventScroll: true});
    activeHeroPin = null;
  }

  function showHero(pin, target) {
    if (!hero || !target?.matches("details.atlas-topic")) return false;
    if (activeHeroPin === pin && !hero.hidden) { closeHero(); return true; }
    copyTopic(hero.querySelector(".hero-atlas-content"), target);
    hero.hidden = false;
    activeHeroPin = pin;
    heroPins.forEach(p => p.setAttribute("aria-expanded", String(p === pin)));
    // No focus transfer or scrolling: the user remains on the illustration.
    return true;
  }

  if (hero) {
    heroPins.forEach(pin => {
      pin.setAttribute("aria-controls", hero.id);
      pin.setAttribute("aria-expanded", "false");
    });
    hero.querySelector(".hero-atlas-close").addEventListener("click", () => closeHero(true));
    hero.addEventListener("keydown", event => {
      if (event.key === "Escape") { event.preventDefault(); closeHero(true); }
    });
    heroPins.forEach(pin => pin.addEventListener("keydown", event => {
      if (event.key === "Escape" && !hero.hidden) { event.preventDefault(); closeHero(); }
    }));
  }

  function followHash() { return show(document.getElementById(location.hash.slice(1))); }
  if (!followHash() && scenes.length) show(scenes[0]);
  window.addEventListener("hashchange", followHash);
  document.addEventListener("click", event => {
    const link = event.target.closest("a[href^='#atlas-']");
    if (!link || event.defaultPrevented || event.button !== 0 || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
    const target = document.getElementById(link.getAttribute("href").slice(1));
    if (heroPins.includes(link) && showHero(link, target)) {
      event.preventDefault();
      return;
    }
    if (show(target)) {
      // The default fragment jump was the source of the abrupt page movement.
      // Keep scroll position and avoid targeting the hidden fallback details.
      event.preventDefault();
    }
  });
})();

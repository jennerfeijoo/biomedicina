(() => {
  "use strict";
  const root = document.querySelector("#atlas");
  if (!root) return;
  const scenes = [...root.querySelectorAll("[data-atlas-scene]")];
  const selectors = [...root.querySelectorAll("[data-atlas-select]")];
  function select(scene) {
    scenes.forEach(s => { s.hidden = s !== scene; });
    selectors.forEach(a => {
      if (a.dataset.atlasSelect === scene.dataset.atlasScene) a.setAttribute("aria-current", "true");
      else a.removeAttribute("aria-current");
    });
  }
  function show(target) {
    const scene = target?.closest("[data-atlas-scene]");
    if (!scene || !root.contains(scene)) return false;
    select(scene);
    if (target.matches("details.atlas-topic")) target.open = true;
    return true;
  }
  function followHash() { return show(document.getElementById(location.hash.slice(1))); }
  if (!followHash() && scenes.length) select(scenes[0]);
  window.addEventListener("hashchange", followHash);
  document.addEventListener("click", event => {
    const link = event.target.closest("a[href^='#atlas-']");
    if (!link || event.defaultPrevented || event.button !== 0 || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
    show(document.getElementById(link.getAttribute("href").slice(1)));
  });
})();

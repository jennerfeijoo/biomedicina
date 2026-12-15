/* Exercise the actual browser script against a minimal event/DOM fixture.
 * No browser or layout is simulated: the assertions target state and default-action cancellation.
 */
const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");
class Node {
  constructor(tag, id = "", text = "") {
    this.tag = tag; this.id = id; this.textContent = text; this.hidden = false;
    this.attrs = {}; this.dataset = {}; this.handlers = {}; this.children = [];
  }
  setAttribute(k,v) { this.attrs[k] = String(v); }
  getAttribute(k) { return this.attrs[k] ?? null; }
  removeAttribute(k) { delete this.attrs[k]; }
  addEventListener(k,f) { this.handlers[k] = f; }
  append(...nodes) { this.children.push(...nodes); }
  prepend(...nodes) { this.children.unshift(...nodes); }
  replaceChildren(...nodes) { this.children = nodes; }
  cloneNode() { return new Node(this.tag, "", this.textContent); }
  matches(s) { return s === "details.atlas-topic" && this.tag === "details"; }
  closest(s) {
    if (s === "[data-atlas-scene]") return this.scene || null;
    if (s === "a[href^='#atlas-']") return this.tag === "a" ? this : null;
    return null;
  }
  focus(opts) { this.focusOptions = opts; }
}
const root = new Node("section","atlas"), hero = new Node("aside","hero-atlas-panel");
hero.hidden = true;
const heroContent = new Node("div"), close = new Node("button");
hero.querySelector = s => s === ".hero-atlas-content" ? heroContent : close;
const ids = {}, scenes = [], selectors = [];
for (const name of ["celula","datos"]) {
  const scene = new Node("section","atlas-"+name); scene.scene = scene;
  scene.dataset.atlasScene = name; ids[scene.id] = scene; scenes.push(scene);
  const items = [], pins = [], topics = new Node("div");
  for (let i=1;i<=4;i++) {
    const item = new Node("details",scene.id+"-"+i);
    item.scene=scene; ids[item.id]=item; items.push(item);
    const summary = new Node("summary","",i+"Tema "+i);
    item.querySelector = () => summary;
    item.querySelectorAll = () => [new Node("p","","Explicación "+i),new Node("ul","","Cursos "+i)];
    const pin = new Node("a"); pin.setAttribute("href","#"+item.id); pins.push(pin);
  }
  topics.querySelectorAll = () => items;
  scene.querySelector = () => topics; scene.querySelectorAll = () => pins;
  scene.items=items; scene.pins=pins; scene.topics=topics;
  const selector=new Node("a"); selector.dataset.atlasSelect=name;
  selector.setAttribute("href","#"+scene.id); selectors.push(selector);
}
root.querySelectorAll = s => s === "[data-atlas-scene]" ? scenes : selectors;
root.contains = scene => scenes.includes(scene);
const heroPin = new Node("a"); heroPin.setAttribute("href","#"+scenes[0].items[2].id);
const document = new Node("document");
document.querySelector = s => s === "#atlas" ? root : hero;
document.querySelectorAll = () => [heroPin];
document.createElement = tag => new Node(tag);
document.getElementById = id => ids[id] || null;
const window = new Node("window"), location = {hash:""};
vm.runInNewContext(fs.readFileSync("assets/js/atlas.js","utf8"),{document,window,location});
function click(target) {
  const event={target,button:0,defaultPrevented:false,preventDefault(){this.defaultPrevented=true;}};
  document.handlers.click(event);
  return event;
}
const a=scenes[0], b=scenes[1];
assert.equal(a.hidden,false); assert.equal(b.hidden,true);
assert.equal(a.items.every(x=>x.hidden),true);
assert.equal(click(a.pins[3]).defaultPrevented,true);
assert.equal(a.pins[3].attrs["aria-current"],"true");
assert.equal(a.pins[0].attrs["aria-current"],undefined);
assert.equal(a.topics.children[1].children[0].textContent,"Tema 4");
assert.equal(location.hash,"");
assert.equal(click(selectors[1]).defaultPrevented,true);
assert.equal(a.hidden,true); assert.equal(b.hidden,false);
assert.equal(click(b.pins[2]).defaultPrevented,true);
assert.equal(b.topics.children[1].children[0].textContent,"Tema 3");
assert.equal(click(heroPin).defaultPrevented,true);
assert.equal(hero.hidden,false); assert.equal(heroPin.attrs["aria-expanded"],"true");
assert.equal(b.hidden,false); // hero preview does not move/switch the atlas
assert.equal(heroContent.children[0].textContent,"Tema 3");
close.handlers.click();
assert.equal(hero.hidden,true); assert.equal(heroPin.focusOptions.preventScroll,true);
assert.equal(click(heroPin).defaultPrevented,true);
assert.equal(click(heroPin).defaultPrevented,true);
assert.equal(hero.hidden,true);
location.hash="#"+a.items[1].id; window.handlers.hashchange();
assert.equal(a.hidden,false); assert.equal(a.pins[1].attrs["aria-current"],"true");
console.log("Atlas interaction: default fragment jumps suppressed; readout, scene, hero and deep-link state OK.");

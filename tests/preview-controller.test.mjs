// SPDX-License-Identifier: MPL-2.0
// Executes the real preview entry module with deliberately small DOM doubles.
// Not browser/Gecko rendering or accessibility testing.
import test from "node:test";
import assert from "node:assert/strict";

class Element {
  constructor() {
    this.dataset = {};
    this.attrs = new Map();
    this.children = [];
    this.events = new Map();
    this.hidden = false;
    this.disabled = true;
    this.textContent = "";
    const css = new Map();
    this.style = {setProperty:(k,v)=>css.set(k,v), getPropertyValue:k=>css.get(k)||""};
  }
  setAttribute(k,v) { this.attrs.set(k,String(v)); }
  getAttribute(k) { return this.attrs.get(k)??null; }
  removeAttribute(k) { this.attrs.delete(k); }
  get src() { return this.attrs.get("src")??""; }
  append(...children) { this.children.push(...children); }
  addEventListener(k,f) { (this.events.get(k)??this.events.set(k,[]).get(k)).push(f); }
  emit(k,event={}) { for (const f of this.events.get(k)||[]) f(event); }
  querySelector() { return this.children[0]; }
  getBoundingClientRect() { return {left:0,top:0,width:100,height:50}; }
}
class Medium extends Element {
  matches=false;
  change(matches) {this.matches=matches;this.emit("change", {matches});}
}

test("actual local preview module: both images, independent off, contrast and motion", async () => {
  const root = new Element(), target = new Element(), star = new Element();
  target.append(star);
  const cards = new Element(), label = new Element(), status = new Element();
  const hero = new Element(), scene = new Element();
  const elements = new Map([["motion-target",target],["theme-cards",cards],["theme-label",label],["announcement",status],
    ["hero-wallpaper",hero],["newtab-wallpaper",scene]]);
  const buttons = (key,values) => values.map(v=>{
    const b = new Element();b.dataset[key]=v;b.textContent=v;b.disabled=true;return b;
  });
  const sceneControls=buttons("wallpaper",["sunset","rain","off"]);
  const motionControls=buttons("motion",["off","soft","jelly"]);
  const reduced=new Medium(), forced=new Medium();
  const documentEvents=new Element();
  const mockDocument={documentElement:root,hidden:false,getElementById:id=>elements.get(id),
    createElement:()=>new Element(),addEventListener:documentEvents.addEventListener.bind(documentEvents),
    querySelectorAll(sel) {
      if(sel==="[data-theme-id]")return cards.children;
      if(sel==="button[data-wallpaper]")return sceneControls;
      if(sel==="button[data-motion]")return motionControls;
      throw new Error("unexpected selector "+sel);
    }};
  globalThis.document=mockDocument;
  globalThis.matchMedia=query=>query.includes("forced-colors")?forced:reduced;
  try {
    await import("../preview/preview.mjs");
    assert.equal(cards.children.length,7);
    assert.equal(hero.src,scene.src);
    assert.match(hero.src,/\/design\/wallpapers\/sunset\.webp$/);
    assert.equal(sceneControls[0].getAttribute("aria-pressed"),"true");
    assert.ok([...sceneControls,...motionControls].every(x=>x.disabled===false));
    sceneControls[1].emit("click");
    assert.match(hero.src,/\/rain\.webp$/);
    assert.equal(hero.src,scene.src);
    assert.equal(label.textContent,"Дождливое окно");
    sceneControls[2].emit("click");
    assert.equal(hero.getAttribute("src"),null);
    assert.equal(scene.getAttribute("src"),null);
    assert.ok(hero.hidden&&scene.hidden);
    cards.children.find(b=>b.dataset.themeId==="moon").emit("click");
    assert.equal(root.dataset.theme,"moon");
    assert.equal(root.dataset.wallpaper,"off");
    assert.equal(scene.getAttribute("src"),null);
    sceneControls[0].emit("click");
    assert.equal(root.dataset.wallpaper,"sunset");
    forced.change(true);
    assert.equal(root.dataset.wallpaper,"off");
    assert.equal(hero.getAttribute("src"),null);
    assert.match(label.textContent,/контраст/);
    assert.equal(sceneControls[0].getAttribute("aria-pressed"),"true");
    forced.change(false);
    assert.match(scene.src,/sunset\.webp$/);
    target.emit("pointermove",{pointerType:"mouse",clientX:100,clientY:50});
    assert.notEqual(star.style.getPropertyValue("--x"),"0px");
    reduced.change(true);
    target.emit("pointermove",{pointerType:"mouse",clientX:100,clientY:50});
    assert.equal(star.style.getPropertyValue("--x"),"0px");
    reduced.change(false);
    motionControls[0].emit("click");
    target.emit("pointerdown",{pointerType:"mouse"});
    assert.equal(star.style.getPropertyValue("--scale"),"1");
    motionControls[1].emit("click");
    target.emit("pointermove",{pointerType:"touch",clientX:100,clientY:50});
    assert.equal(star.style.getPropertyValue("--x"),"0px");
    target.emit("pointermove",{pointerType:"mouse",clientX:100,clientY:50});
    mockDocument.hidden=true;
    documentEvents.emit("visibilitychange");
    assert.equal(star.style.getPropertyValue("--x"),"0px");
  } finally {
    delete globalThis.document;
    delete globalThis.matchMedia;
  }
});

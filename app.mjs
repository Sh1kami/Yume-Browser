// SPDX-License-Identifier: MPL-2.0
import {palettes} from "./assets/palettes.mjs";
const screenshots=Object.freeze({
  sunset:Object.freeze({file:"assets/preview-sunset.webp",name:"Сакура на закате",alt:"Скриншот текущей дизайн-лаборатории Yume, новая вкладка с закатом"}),
  rain:Object.freeze({file:"assets/preview-rain.webp",name:"Дождливое окно",alt:"Скриншот текущей дизайн-лаборатории Yume, новая вкладка с ночным дождём"}),
});
const buttons=[...document.querySelectorAll("button[data-scene]")],figure=document.getElementById("preview-window"),
 image=document.getElementById("screen-image"),caption=document.getElementById("screen-name"),
 enlarge=document.getElementById("enlarge-shot"),status=document.getElementById("scene-status");
let active="sunset",generation=0;
async function showScene(scene) {
  if(!Object.hasOwn(screenshots,scene))return;
  const revision=++generation;
  if(scene===active){figure.removeAttribute("aria-busy");return}
  figure.setAttribute("aria-busy","true");
  const target=screenshots[scene],preload=new Image();
  try {
    preload.src=target.file;
    await preload.decode();
    if(revision!==generation)return;
    image.src=target.file;image.alt=target.alt;caption.textContent=target.name;enlarge.href=target.file;
    active=scene;
    for(const b of buttons)b.setAttribute("aria-pressed",String(b.dataset.scene===scene));
    status.textContent="Показан скриншот: "+target.name;
  } catch {
    if(revision===generation)status.textContent="Не удалось открыть эту сцену. Предыдущий скриншот остался на месте.";
  } finally {
    if(revision===generation)figure.removeAttribute("aria-busy");
  }
}
for(const b of buttons){
  if(!Object.hasOwn(screenshots,b.dataset.scene))continue;
  b.disabled=false;b.addEventListener("click",()=>void showScene(b.dataset.scene));
}
const sample=document.getElementById("palette-sample"),paletteName=document.getElementById("palette-name"),
 paletteButtons=[...document.querySelectorAll("button[data-palette]")];
for(const b of paletteButtons){
  const palette=palettes.find(p=>p.id===b.dataset.palette);
  if(!palette)continue;
  b.disabled=false;
  b.addEventListener("click",()=>{
    sample.dataset.palette=palette.id;paletteName.textContent=palette.name;
    for(const option of paletteButtons)option.setAttribute("aria-pressed",String(option.dataset.palette===palette.id));
  });
}

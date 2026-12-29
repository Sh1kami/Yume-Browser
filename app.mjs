import {palettes} from "./assets/palettes.mjs";
const root=document.documentElement;
const frame=document.getElementById("demo-frame");
const announce=document.getElementById("announcement");
const dialog=document.getElementById("preview-dialog");
const dialogFrame=document.getElementById("dialog-frame");
const expand=document.getElementById("expand");
const reduced=matchMedia("(prefers-reduced-motion: reduce)");
const byId=new Map(palettes.map(p=>[p.id,p]));
const scenes={sunset:{file:"assets/sunset.webp",name:"Сакура на закате"},rain:{file:"assets/rain.webp",name:"Дождливое окно"},neutral:{file:null,name:"Нейтральная"}};
const titles={home:"Новая вкладка",sleep:"Спящие вкладки",extensions:"Расширения"};
let scene="sunset";
function setPressed(selector, key, chosen){
  for(const button of document.querySelectorAll(selector))button.setAttribute("aria-pressed",String(button.dataset[key]===chosen));
}
function resetStar(star){
  if(!star)return;
  star.style.setProperty("--x","0px");star.style.setProperty("--y","0px");star.style.setProperty("--scale","1");
}
function bindStar(container){
  const wordmark=container.querySelector(".wordmark"),star=wordmark?.querySelector(".reactive-star");
  if(!wordmark||!star)return;
  const canMove=e=>!reduced.matches&&root.dataset.motion!=="off"&&!document.hidden&&e.pointerType!=="touch";
  wordmark.addEventListener("pointermove",e=>{
    if(!canMove(e))return;
    const rect=wordmark.getBoundingClientRect();
    const clamp=n=>Math.min(6,Math.max(-6,n));
    star.style.setProperty("--x",clamp((e.clientX-rect.left-rect.width/2)/Math.max(1,rect.width)*13)+"px");
    star.style.setProperty("--y",clamp((e.clientY-rect.top-rect.height/2)/Math.max(1,rect.height)*13)+"px");
  },{passive:true});
  wordmark.addEventListener("pointerdown",e=>{if(canMove(e))star.style.setProperty("--scale",".94");});
  for(const name of ["pointerleave","pointerup","pointercancel"])wordmark.addEventListener(name,()=>resetStar(star));
}
function resetAll(){for(const star of document.querySelectorAll(".reactive-star"))resetStar(star);}
function setView(view, notify=true){
  if(!Object.hasOwn(titles,view))return;
  frame.dataset.view=view;
  for(const pane of frame.querySelectorAll("[data-pane]"))pane.hidden=pane.dataset.pane!==view;
  frame.querySelector(".tab-text").textContent=view==="home"?"Новая вкладка":titles[view];
  setPressed("[data-feature]","feature",view);resetAll();
  if(notify)announce.textContent="Показан экран: "+titles[view]+".";
}
function renderTheme(id){
  const palette=byId.get(id);
  if(!palette)return;
  root.dataset.theme=id;
  for(const key of ["chrome","toolbar","tab","accent","text","muted","sky","horizon"])root.style.setProperty("--"+key,palette[key]);
  setPressed("[data-theme-select]","themeSelect",id);
}
function setScene(name){
  if(!Object.hasOwn(scenes,name))return;
  const data=scenes[name],image=frame.querySelector(".scene-art");
  scene=name;root.dataset.scene=name;
  if(data.file){
    // Browser cancels/replaces earlier image loads; no async caption write.
    if(image.getAttribute("src")!==data.file)image.setAttribute("src",data.file);
  }
  frame.querySelector(".scene-name").textContent=data.name;
  setPressed("[data-scene-select]","sceneSelect",name);
}
for(const b of document.querySelectorAll("[data-scene-select]")){
  b.disabled=false;
  b.addEventListener("click",()=>{renderTheme(b.dataset.sceneSelect==="rain"?"rain":"sakura");setScene(b.dataset.sceneSelect);setView("home",false);announce.textContent="Сцена: "+scenes[scene].name;});
}
for(const b of document.querySelectorAll("[data-theme-select]")){
  b.disabled=false;
  b.addEventListener("click",()=>{
    const id=b.dataset.themeSelect;renderTheme(id);
    setScene(id==="neutral"?"neutral":id==="rain"||id==="moon"||id==="winter"?"rain":"sunset");
    setView("home",false);announce.textContent="Палитра: "+byId.get(id).name;
  });
}
for(const b of document.querySelectorAll("[data-feature]")){
  b.disabled=false;
  b.addEventListener("click",event=>{
    setView(b.dataset.feature);
    if(event.detail>0){
      const rect=frame.getBoundingClientRect();
      if(rect.bottom<130||rect.top>innerHeight-150)document.getElementById("demo").scrollIntoView({block:"start",behavior:reduced.matches||root.dataset.motion==="off"?"instant":"smooth"});
    }
  });
}
for(const b of document.querySelectorAll("[data-motion-select]")){
  b.disabled=false;
  b.addEventListener("click",()=>{
    const mode=b.dataset.motionSelect;
    if(!["off","soft","jelly"].includes(mode))return;
    root.dataset.motion=mode;setPressed("[data-motion-select]","motionSelect",mode);
    resetAll();announce.textContent="Движение: "+b.textContent;
  });
}
bindStar(frame);
document.addEventListener("visibilitychange",()=>{if(document.hidden)resetAll();});
reduced.addEventListener("change",resetAll);
if(typeof dialog.showModal==="function"){
  expand.hidden=false;
  expand.addEventListener("click",()=>{
    const clone=frame.cloneNode(true);
    clone.removeAttribute("id");
    bindStar(clone);
    dialogFrame.replaceChildren(clone);
    dialog.showModal();
    document.getElementById("close-dialog").focus();
  });
  document.getElementById("close-dialog").addEventListener("click",()=>dialog.close());
  dialog.addEventListener("close",()=>{dialogFrame.replaceChildren();resetAll();expand.focus();});
}

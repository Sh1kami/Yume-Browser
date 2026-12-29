import { palettes } from "../design/palettes.mjs";
const root=document.documentElement, target=document.getElementById("motion-target"), star=target.querySelector("img");
const cards=document.getElementById("theme-cards"), label=document.getElementById("theme-label"), status=document.getElementById("announcement");
const reduced=matchMedia("(prefers-reduced-motion: reduce)");
function applyTheme(p){
  root.dataset.theme=p.id;
  for(const key of ["chrome","toolbar","tab","accent","text","muted","sky","horizon"])root.style.setProperty("--"+key,p[key]);
  for(const b of cards.querySelectorAll("button"))b.setAttribute("aria-pressed",String(b.dataset.themeId===p.id));
  label.textContent=p.name;status.textContent="Палитра: "+p.name;
}
for(const p of palettes){
 const b=document.createElement("button");b.type="button";b.className="theme-card";b.dataset.themeId=p.id;b.setAttribute("aria-pressed","false");
 const swatch=document.createElement("span");swatch.className="swatches";swatch.style.setProperty("--sample-sky",p.sky);swatch.style.setProperty("--sample-horizon",p.horizon);swatch.style.setProperty("--sample-accent",p.accent);swatch.setAttribute("aria-hidden","true");
 const name=document.createElement("strong");name.textContent=p.name;
 const hint=document.createElement("span");hint.textContent="Палитра · эскиз";
 b.append(swatch,name,hint);b.addEventListener("click",()=>applyTheme(p));cards.append(b);
}
for(const b of document.querySelectorAll(".motion-controls button"))b.addEventListener("click",()=>{
 root.dataset.motion=b.dataset.motion;
 for(const item of document.querySelectorAll(".motion-controls button"))item.setAttribute("aria-pressed",String(item===b));
 reset();status.textContent="Движение: "+b.textContent;
});
const reset=()=>{star.style.setProperty("--x","0px");star.style.setProperty("--y","0px");star.style.setProperty("--scale","1");};
target.addEventListener("pointermove",e=>{
 if(reduced.matches||root.dataset.motion==="off"||e.pointerType==="touch")return;
 const r=target.getBoundingClientRect();const x=(e.clientX-r.left-r.width/2)/Math.max(r.width,1)*10,y=(e.clientY-r.top-r.height/2)/Math.max(r.height,1)*10;
 star.style.setProperty("--x",Math.max(-6,Math.min(6,x))+"px");star.style.setProperty("--y",Math.max(-6,Math.min(6,y))+"px");
});
target.addEventListener("pointerleave",reset);
target.addEventListener("pointerdown",()=>{if(!reduced.matches&&root.dataset.motion!=="off")star.style.setProperty("--scale",".94");});
target.addEventListener("pointerup",reset);target.addEventListener("pointercancel",reset);
document.addEventListener("visibilitychange",()=>{if(document.hidden)reset();});reduced.addEventListener("change",reset);
applyTheme(palettes[0]);

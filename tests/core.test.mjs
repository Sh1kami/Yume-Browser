import test from "node:test";
import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { parseThemeManifest,verifyAssetBytes,decodedAssetMatches } from "../core/theme-manifest.mjs";
import { canPlayWallpaper,selectWallpaperOwner,tabSleepDecision } from "../core/lifecycle.mjs";
import { palettes } from "../design/palettes.mjs";
const bytes = new Uint8Array([1,2,3,4]);
const asset = {file:"poster.webp",mime:"image/webp",bytes:4,sha256:createHash("sha256").update(bytes).digest("hex"),width:16,height:16};
const theme = {schemaVersion:1,id:"sakura",name:"Сакура",palette:Object.fromEntries(Object.entries(palettes[0]).filter(([k])=>k!=="id"&&k!=="name")),poster:asset,scene:null};
const parse = value => parseThemeManifest(JSON.stringify(value));
test("finite manifest, exact hash and immutable metadata", async()=>{
 const m=parse(theme); assert.ok(Object.isFrozen(m)&&Object.isFrozen(m.palette)&&Object.isFrozen(m.poster));
 assert.equal(await verifyAssetBytes(m.poster,bytes),true);
 assert.equal(await verifyAssetBytes(m.poster,new Uint8Array([1,2,3,5])),false);
 assert.equal(await verifyAssetBytes(m.poster,new Uint8Array([1,2,3])),false);
 assert.equal(decodedAssetMatches(m.poster,{mime:"image/webp",width:16,height:16,animated:false}),true);
 assert.equal(decodedAssetMatches(m.poster,{mime:"image/png",width:16,height:16,animated:false}),false);
});
test("rejects arbitrary CSS, script, URL, path traversal, format and size",()=>{
 for(const v of [
  {...theme,css:"body{}"}, {...theme,script:"alert(1)"}, {...theme,url:"https://example.test"},
  {...theme,poster:{...asset,file:"../poster.webp"}}, {...theme,poster:{...asset,file:"photo.svg",mime:"image/svg+xml"}},
  {...theme,poster:{...asset,bytes:9*1024*1024}}, {...theme,poster:{...asset,width:4000}},
  {...theme,poster:{...asset,sha256:"a"}}, {...theme,poster:{...asset,sha256:[asset.sha256]}},
  {...theme,poster:{...asset,mime:"constructor"}}, {...theme,palette:{...theme.palette,text:theme.palette.tab}}, {...theme,palette:{...theme.palette,accent:"url(https://example.test)"}},
  {...theme,name:"x\u202ey"}, {...theme,id:"../../bad"}, {...theme,poster:{...asset,file:"x.exe"}},
 ])assert.throws(()=>parse(v),/Invalid theme manifest/);
 assert.throws(()=>parseThemeManifest("x".repeat(16385)));
});
test("video metadata bounds, no audio, decoder verification",()=>{
 const scene={...asset,file:"loop.webm",mime:"video/webm",durationMs:2000,fps:24,audio:false};
 assert.equal(parse({...theme,scene}).scene.fps,24);
 for(const bad of [{fps:60},{audio:true},{durationMs:21000},{mime:"application/javascript"},{bytes:36*1024*1024}])
   assert.throws(()=>parse({...theme,scene:{...scene,...bad}}));
 const decoded={mime:scene.mime,width:scene.width,height:scene.height,durationMs:1999,fps:24,audioTracks:0};
 assert.equal(decodedAssetMatches(scene,decoded),true);
 assert.equal(decodedAssetMatches(scene,{...decoded,audioTracks:1}),false);
});
const live={id:"tab-1",internalNewTab:true,activeTab:true,selectedWindow:true,windowFocused:true,windowVisible:true,screenUnlocked:true,hasValidatedScene:true,privateWindow:false,motion:"soft",reducedMotion:false,onBattery:false};
test("only one visible acquired scene, private/reduced/battery/unknown fallbacks",()=>{
 assert.equal(selectWallpaperOwner([live]),"tab-1");
 assert.equal(selectWallpaperOwner([live,{...live,id:"tab-2"}]),null);
 for(const k of ["internalNewTab","activeTab","selectedWindow","windowFocused","windowVisible","screenUnlocked","hasValidatedScene"]){
  assert.equal(canPlayWallpaper({...live,[k]:false}),false); assert.equal(canPlayWallpaper({...live,[k]:undefined}),false);
 }
 for(const v of [{privateWindow:true},{reducedMotion:true},{onBattery:true},{motion:"off"},{onBattery:undefined}])assert.equal(canPlayWallpaper({...live,...v}),false);
 assert.equal(canPlayWallpaper({...live,onBattery:true,allowBatteryMotion:true}),true);
});
const safeTab={nativeDiscardable:true,snapshotCurrent:true,connected:true,selected:false,privateWindow:false,audible:false,playingMedia:false,recording:false,webRTC:false,pictureInPicture:false,loading:false,activeTransfer:false,unsavedForm:false,siteExcluded:false,alreadyDiscarded:false,pinned:false,lastActiveMs:0};
test("tab timer conservative negatives and native state unknown",()=>{
 const now=31*60000,cfg={mode:"balanced"};
 assert.deepEqual(tabSleepDecision(safeTab,cfg,now),{eligible:true,reason:"idle"});
 for(const k of ["selected","privateWindow","audible","playingMedia","recording","webRTC","pictureInPicture","loading","activeTransfer","unsavedForm","siteExcluded","alreadyDiscarded","pinned"]){
  assert.equal(tabSleepDecision({...safeTab,[k]:true},cfg,now).eligible,false,k);
  assert.equal(tabSleepDecision({...safeTab,[k]:undefined},cfg,now).eligible,false,k);
 }
 for(const k of ["nativeDiscardable","snapshotCurrent","connected"])assert.equal(tabSleepDecision({...safeTab,[k]:undefined},cfg,now).eligible,false);
 assert.equal(tabSleepDecision(safeTab,{mode:"off"},now).eligible,false);
 assert.equal(tabSleepDecision(safeTab,{...cfg,idleMs:1},now).eligible,false);
 assert.equal(tabSleepDecision({...safeTab,lastActiveMs:now},cfg,now).eligible,false);
});
function luminance(h){const a=h.slice(1).match(/../g).map(x=>parseInt(x,16)/255).map(x=>x<=.04045?x/12.92:((x+.055)/1.055)**2.4);return .2126*a[0]+.7152*a[1]+.0722*a[2];}
test("palette text contrast against chrome/toolbar/tab >= 4.5",()=>{
 assert.equal(new Set(palettes.map(x=>x.id)).size,7);
 for(const p of palettes) for(const bg of ["chrome","toolbar","tab"]){
  const l=[luminance(p.text),luminance(p[bg])].sort((a,b)=>b-a);assert.ok((l[0]+.05)/(l[1]+.05)>=4.5,p.id+" "+bg);
 }
});

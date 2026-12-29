// SPDX-License-Identifier: MPL-2.0
import test from "node:test";
import assert from "node:assert/strict";
import {readFile} from "node:fs/promises";
import vm from "node:vm";
import {
  projectLinks, getProjectLink, sourceDevUpdatePolicy, dismissalKey,
  shouldShowStarReminder, dismissStarReminder,
} from "../core/support-policy.mjs";

const patch = await readFile(new URL("../native/patches/0004-yume-source-dev-about-support.patch", import.meta.url), "utf8");
const preview = await readFile(new URL("../preview/index.html", import.meta.url), "utf8");

test("fixed links open the verified Yume site, release list and explicit issue forms only", () => {
  assert.ok(Object.isFrozen(projectLinks));
  for (const [key,href] of Object.entries(projectLinks)) {
    const url=new URL(href);
    assert.equal(url.protocol,"https:");
    if(key==="website") {
      assert.equal(href,"https://sh1kami.github.io/Yume-Browser/");
      assert.equal(url.hostname,"sh1kami.github.io");
      assert.equal(url.pathname,"/Yume-Browser/");
    } else {
      assert.equal(url.hostname,"github.com");
      assert.match(url.pathname,/^\/Sh1kami\/Yume-Browser(?:\/|$)/);
    }
    assert.equal(url.hash,"");
    assert.equal(url.username,"");
    assert.equal(url.password,"");
    assert.equal(getProjectLink(key),href);
    const tag=preview.match(/<a\b[^>]*>/g).find(x=>x.includes('data-project-link="'+key+'"'));
    assert.ok(tag?.includes('href="'+href+'"'));
    assert.ok(patch.includes('href="'+href+'"'));
    if(key.endsWith("Form")) {
      assert.equal(url.pathname,"/Sh1kami/Yume-Browser/issues/new");
      assert.deepEqual([...url.searchParams.keys()],["title"]);
      assert.equal(url.searchParams.get("title"),key==="bugForm"?"Bug: ":"Idea: ");
    } else assert.equal(url.search,"");
  }
  for (const invalid of ["__proto__","constructor","websiteSource","download","update","https://example.invalid",null,{}]) {
    assert.equal(getProjectLink(invalid),null);
  }
  assert.match(preview,/target="_blank" rel="noopener noreferrer" referrerpolicy="no-referrer"/);
  assert.match(preview,/не связан с Mozilla и не одобрен ею/);
  assert.match(patch,/not affiliated with or endorsed by Mozilla/);
  assert.ok(!patch.includes("aboutDialog-appUpdater.js b/") && !patch.includes("MOZ_VERIFY_MAR_SIGNATURE"));
});

test("source-dev update state cannot claim check, available, signed, current or install", () => {
  assert.deepEqual(sourceDevUpdatePolicy,{
    state:"unavailable-source-dev",canCheck:false,canDownload:false,
    canInstall:false,currentVersionVerified:false,manualNavigation:"releases",
  });
  assert.ok(Object.isFrozen(sourceDevUpdatePolicy));
  assert.match(preview,/data-update-state="unavailable-source-dev"/);
  assert.match(patch,/Checking and installing updates are unavailable/);
  assert.throws(()=>{sourceDevUpdatePolicy.canCheck=true},TypeError);
});

test("star reminder persistence is local and only when explicitly dismissed", () => {
  const calls=[],store=new Map();
  const storage={getItem:k=>store.get(k),setItem:(k,v)=>{calls.push([k,v]);store.set(k,v);}};
  assert.equal(shouldShowStarReminder(storage),true);
  assert.deepEqual(calls,[]);
  dismissStarReminder(storage);
  assert.deepEqual(calls,[[dismissalKey,"1"]]);
  assert.equal(shouldShowStarReminder(storage),false);
  const blocked={getItem(){throw Error("blocked")},setItem(){throw Error("blocked")}};
  assert.equal(shouldShowStarReminder(blocked),true);
  assert.doesNotThrow(()=>dismissStarReminder(blocked));
});

function authoredNativeFunction() {
  const lines=patch.split("\n");
  const start=lines.indexOf("+function initYumeDevSupport() {");
  assert.ok(start>=0);
  const end=lines.findIndex((s,i)=>i>start&&(s==="+}"||s===" }"));
  assert.ok(end>start);
  return lines.slice(start,end+1).map(s=>s.slice(1)).join("\n");
}
function nativeFixture({constants={},appinfo={},dismissed=false,locked=false,missing=false}={}) {
  const writes=[],events=new Map();
  const nodes=new Map([
    ["yume-dev-support",{hidden:true}],
    ["yume-dev-star-reminder",{hidden:true}],
    ["yume-dev-star-dismiss",{addEventListener:(name,f)=>events.set(name,f)}],
    ["releasenotes",{hidden:false}],
  ]);
  if(missing)nodes.delete("yume-dev-support");
  const context={
    AppConstants:{MOZ_UPDATER:false,MOZILLA_OFFICIAL:false,
      MOZ_APP_NAME:"yumedev",MOZ_APP_BASENAME:"YumeDev",MOZ_UPDATE_CHANNEL:"yume-source-dev",...constants},
    Services:{appinfo:{vendor:"Yume",name:"YumeDev",...appinfo},prefs:{
      getBoolPref:(name,fallback)=>{assert.equal(name,"browser.yume.support.starReminderDismissed");assert.equal(fallback,false);return dismissed},
      setBoolPref:(name,val)=>{if(locked)throw Error("locked");writes.push([name,val])},
    }},
    document:{getElementById:id=>nodes.get(id)||null},
  };
  vm.runInNewContext(authoredNativeFunction()+"\ninitYumeDevSupport();",context);
  return {nodes,writes,events};
}
test("actual authored native About function is exact identity/no-updater gated", () => {
  for (const params of [
    {constants:{MOZ_UPDATER:true}}, {constants:{MOZ_UPDATER:undefined}},
    {constants:{MOZILLA_OFFICIAL:true}}, {constants:{MOZ_APP_NAME:"firefox"}},
    {constants:{MOZ_APP_BASENAME:"Firefox"}}, {constants:{MOZ_UPDATE_CHANNEL:"release"}},
    {appinfo:{vendor:"Mozilla"}}, {appinfo:{name:"Firefox"}}, {missing:true},
  ]) {
    const f=nativeFixture(params);
    if(!params.missing)assert.equal(f.nodes.get("yume-dev-support").hidden,true);
    assert.equal(f.nodes.get("releasenotes").hidden,false);
    assert.equal(f.events.size,0);
    assert.deepEqual(f.writes,[]);
  }
  const f=nativeFixture();
  assert.equal(f.nodes.get("yume-dev-support").hidden,false);
  assert.equal(f.nodes.get("releasenotes").hidden,true);
  assert.equal(f.nodes.get("yume-dev-star-reminder").hidden,false);
  assert.deepEqual(f.writes,[]);
  f.events.get("command")({isTrusted:false});
  assert.equal(f.nodes.get("yume-dev-star-reminder").hidden,false);
  assert.deepEqual(f.writes,[]);
  f.events.get("command")({isTrusted:true});
  assert.equal(f.nodes.get("yume-dev-star-reminder").hidden,true);
  assert.deepEqual(f.writes,[["browser.yume.support.starReminderDismissed",true]]);
  assert.equal(nativeFixture({dismissed:true}).nodes.get("yume-dev-star-reminder").hidden,true);
  const locked=nativeFixture({locked:true});
  assert.doesNotThrow(()=>locked.events.get("command")({isTrusted:true}));
  assert.equal(locked.nodes.get("yume-dev-star-reminder").hidden,true);
  assert.deepEqual(locked.writes,[]);
});

test("real preview support controller: no network, invalid link removed, only trusted dismiss persists", async () => {
  const writes=[],storage=new Map(),events=new Map();
  function anchor(key,href) {
    const attrs=new Map([["href",href]]);
    return {dataset:{projectLink:key},getAttribute:k=>attrs.get(k),removeAttribute:k=>attrs.delete(k),setAttribute:(k,v)=>attrs.set(k,v)};
  }
  const links=Object.entries(projectLinks).map(([key,href])=>anchor(key,href));
  const untrusted=anchor("bugForm","https://example.invalid/form");
  links.push(untrusted);
  const status={dataset:{}},reminder={hidden:false},dismiss={disabled:true,addEventListener:(name,fn)=>events.set(name,fn)};
  const mock={getElementById:id=>({"source-dev-update-status":status,"star-reminder":reminder,"star-reminder-dismiss":dismiss}[id]),
    querySelectorAll:()=>links};
  globalThis.document=mock;
  globalThis.sessionStorage={getItem:k=>storage.get(k),setItem:(k,v)=>{writes.push([k,v]);storage.set(k,v)}};
  try {
    await import("../preview/support.mjs");
    assert.equal(status.dataset.updateState,"unavailable-source-dev");
    assert.equal(untrusted.getAttribute("href"),undefined);
    assert.equal(untrusted.getAttribute("aria-disabled"),"true");
    assert.equal(reminder.hidden,false);assert.equal(dismiss.disabled,false);
    assert.deepEqual(writes,[]);
    events.get("click")({isTrusted:false});
    assert.equal(reminder.hidden,false);assert.deepEqual(writes,[]);
    events.get("click")({isTrusted:true});
    assert.equal(reminder.hidden,true);
    assert.deepEqual(writes,[[dismissalKey,"1"]]);
    reminder.hidden=false;
    await import("../preview/support.mjs?second");
    assert.equal(reminder.hidden,true);
  } finally {
    delete globalThis.document;delete globalThis.sessionStorage;
  }
});

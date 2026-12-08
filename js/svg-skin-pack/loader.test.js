import {test} from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import {DOMParser,parseHTML} from 'linkedom';
import {loadPack,createInstance,validateArtwork} from './loader.js';
import {createWidget} from './widgets.js';
const {document,window}=parseHTML('<html><body></body></html>');
globalThis.document=document;globalThis.DOMParser=DOMParser;globalThis.CSS={escape:s=>s};
function pack(id='studio-digital') {
 const root=new URL(`../../src/unchartable/data/skins/${id}/`,import.meta.url);
 return {manifest:JSON.parse(fs.readFileSync(new URL('manifest.json',root))),defsText:fs.readFileSync(new URL('skin-defs.svg',root),'utf8')};
}
const svg=()=>document.createElementNS('http://www.w3.org/2000/svg','svg');
test('reject missing symbols, external fetch, ignored attributes and recursive use',async()=>{
 for(const defs of ['<svg><defs/></svg>','<svg><defs><image href="https://example.invalid/x"/></defs></svg>',pack().defsText.replace('fill="#10242d"','fill="#10242d" fill-opacity="0"')]) {
  await assert.rejects(loadPack(new Blob(),{unzip:async()=>({'manifest.json':JSON.stringify(pack().manifest),'skin-defs.svg':defs})}));
 }
});
test('every production pack validates and creates every appearance',()=>{
 for(const id of JSON.parse(fs.readFileSync(new URL('../../src/unchartable/data/skins/skins.json',import.meta.url),'utf8')).skins.map(s=>s.id)) {
  const p=pack(id);validateArtwork(p.manifest,p.defsText);
  const root=svg();for(const [family,entries] of Object.entries(p.manifest.families)) for(const name of Object.keys(entries)) {
   const inst=createInstance(root,p,family,name,{width:320,height:200});inst.resize(420,240);inst.dispose();
  }
  assert.equal(root.childNodes.length,0);
 }
});
test('different packs and same-id revised bytes have independent definitions/states',()=>{
 const root=svg(),a=createInstance(root,pack(),'chrome','button',{width:120,height:32});
 const changed=pack();changed.defsText=changed.defsText.replaceAll('#20bfa9','#ff00ff');
 const b=createInstance(root,changed,'chrome','button',{width:120,height:32});
 assert.notEqual(a.element.querySelector('use').getAttribute('href'),b.element.querySelector('use').getAttribute('href'));
 const before=root.innerHTML;a.setState('pressed');assert.notEqual(root.innerHTML,before);
 assert.ok(root.innerHTML.includes('#ff00ff'));
 a.setState('normal');assert.equal(root.innerHTML,before);
 assert.throws(()=>a.setState('nonexistent'));a.dispose();b.dispose();assert.equal(root.childNodes.length,0);
});
test('controlled input -> host model -> two observers; updates emit nothing',()=>{
 const root=svg();let events=[];
 const initial={id:'temperature',kind:'numeric',presentation:'knob',minimum:-20,maximum:100,step:.5,value:21.5,formatted:'21.50',units:'°C',mode:'interactive'};
 const a=createWidget(root,pack(),initial,{onEvent:e=>events.push(e)});
 const b=createWidget(root,pack(),{...initial,id:'observer',presentation:'meter',mode:'readonly'});
 const e=new window.Event('keydown',{cancelable:true});Object.defineProperty(e,'key',{value:'ArrowUp'});a.element.dispatchEvent(e);
 assert.deepEqual(events.map(e=>e.type),['input','change']);assert.equal(events[1].value,22);
 assert.equal(a.model.value,21.5);
 a.update({...initial,value:22,formatted:'22.00'});b.update({...initial,id:'observer',presentation:'meter',mode:'readonly',value:22});
 assert.equal(events.length,2);assert.equal(b.model.value,22);
 b.element.dispatchEvent(e);assert.equal(events.length,2);a.dispose();b.dispose();assert.equal(root.childNodes.length,0);
});
test('invalid geometry and missing variants leave no DOM resources',()=>{
 for(const attributes of ['d="M0 0 L1"','d="M0 0 L1e999 2"','d="M0 0 A2 2 0 4 0 1 1"','transform="scale(1e999)"']) {
   const p=pack();p.defsText=p.defsText.replace('</defs>',`<symbol id="bad" viewBox="0 0 10 10"><path ${attributes}/></symbol></defs>`);
   assert.throws(()=>validateArtwork(p.manifest,p.defsText));
 }
 const root=svg();assert.throws(()=>createInstance(root,pack(),'chrome','absent'));assert.equal(root.childNodes.length,0);
});
test('normal and checked artwork survive resizing independently',()=>{
 const root=svg(),a=createInstance(root,pack(),'chrome','checkbox',{width:32,height:32});
 assert.ok(a.element.querySelector('use').getAttribute('href').endsWith('checkbox-normal'));
 a.setState('checked');a.resize(40,40);assert.ok(a.element.querySelector('use').getAttribute('href').endsWith('chrome-checkbox'));
 a.setState('normal');a.resize(32,32);assert.ok(a.element.querySelector('use').getAttribute('href').endsWith('checkbox-normal'));a.dispose();assert.equal(root.childNodes.length,0);
});
test('observations never propose edits and invalid numeric updates preserve model',()=>{
 const root=svg(),events=[];
 const model={id:'level',kind:'numeric',presentation:'meter',minimum:-60,maximum:0,step:1,value:-12,mode:'interactive'};
 const a=createWidget(root,pack(),model,{onEvent:e=>events.push(e)});
 const e=new window.Event('keydown');Object.defineProperty(e,'key',{value:'ArrowUp'});a.element.dispatchEvent(e);assert.equal(events.length,0);
 for(const change of [{peak:NaN},{sweep:0},{orientation:'diagonal'},{segments:0},{thresholds:[[5,'active']]}])assert.throws(()=>a.update({...model,...change}));
 assert.deepEqual(a.model,model);a.update({...model,value:-6});assert.equal(events.length,0);a.dispose();assert.equal(root.childNodes.length,0);
});
test('registry discovers bundled and independently hosted skins with explicit precedence',async()=>{
 const {SkinRegistry}=await import('./loader.js');
 const files=new Map();
 const put=(url,data)=>files.set(url,typeof data==='string'?data:JSON.stringify(data));
 const original=pack(),privatePack=pack();privatePack.manifest.tokens.accent='#123456';
 for(const [base,p] of [['https://native.invalid/',original],['https://project.invalid/',privatePack]]) {
  put(base+'skins.json',{schema:'svg-skin-catalog/v1',skins:[{id:p.manifest.id,href:'skin/'}]});
  put(base+'skin/manifest.json',p.manifest);put(base+'skin/skin-defs.svg',p.defsText);
 }
 const fetcher=async url=>({ok:files.has(String(url)),json:async()=>JSON.parse(files.get(String(url))),text:async()=>files.get(String(url))});
 const registry=new SkinRegistry({searchUrls:['https://project.invalid/'],bundledUrl:'https://native.invalid/',fetch:fetcher});
 assert.equal((await registry.discover()).length,1);
 assert.equal((await loadPack('studio-digital',{searchUrls:['https://project.invalid/'],bundledUrl:'https://native.invalid/',fetch:fetcher})).manifest.tokens.accent,'#123456');
 assert.equal((await registry.load('studio-digital')).manifest.tokens.accent,'#123456');
 assert.notEqual((await registry.load('builtin:studio-digital')).manifest.tokens.accent,'#123456');
 put('https://project.invalid/skins.json',{schema:'svg-skin-catalog/v1',skins:[{id:'bad',href:'../escape/'}]});
 await assert.rejects(registry.discover());
 await assert.rejects(new SkinRegistry({searchUrls:['file:///private/skins/'],bundledUrl:null}).discover());
});

test('default catalogue fetch retains the browser global receiver',async()=>{
 const {SkinRegistry}=await import('./loader.js');
 const original=globalThis.fetch;
 try {
  globalThis.fetch=async function(url) {
   assert.equal(this,globalThis,'browser fetch rejects a registry receiver');
   return {ok:true,json:async()=>({schema:'svg-skin-catalog/v1',skins:[]})};
  };
  assert.deepEqual(await new SkinRegistry({bundledUrl:'https://native.invalid/'}).discover(),[]);
 } finally {globalThis.fetch=original;}
});

test('exact proposals, out-of-range observations and compact fixed-zone strips',async()=>{
 const {numericProposal}=await import('./numeric.js');
 assert.equal(numericProposal('0.30000000000000004',0,1,'0.1').exact,'0.3');
 assert.equal(numericProposal('-0.15',-1,1,'0.1',0).exact,'-0.1');
 assert.equal(numericProposal(1,0,1,'0.3').tick,null);
 assert.equal(numericProposal('9007199254740993',0,'9007199254741000',1).tick,'9007199254740993');
 const model={id:'left',kind:'numeric',presentation:'segmented',minimum:-54,maximum:0,value:6,peak:12,range_policy:'clamp',mode:'readonly',show_text:false,segments:18,segment_gap:1,orientation:'vertical',thresholds:[[-54,'connected'],[-18,'running'],[-6,'failed']]};
 const widget=createWidget(svg(),pack('bubble-trouble'),model,{width:22,height:80});
 assert.equal(widget.model.value,6);assert.equal(widget.model.peak,12);
 assert.equal(widget.element.querySelectorAll('text').length,0);
 widget.update({...model,value:null});assert.equal(widget.model.value,null);widget.dispose();
});

test('window intents remain controlled and maximize/restore keeps control identity',async()=>{
 const {createWindow,windowLayout}=await import('./windows.js');
 const events=[],root=svg(),model={id:'editor',title:'Code',width:400,height:240,active:true};
 const a=createWindow(root,pack(),model,{onEvent:e=>events.push(e)});
 const b=createWindow(root,pack(),{...model,id:'terminal',active:false});
 const child=document.createElementNS('http://www.w3.org/2000/svg','text');child.textContent='authoritative content';a.content.appendChild(child);
 const button=a.element.querySelector('[aria-label="maximize"]');
 button.dispatchEvent(new window.Event('click'));
 assert.equal(events[0].type,'maximize');assert.equal(a.model.presentation,undefined); // host rejects
 a.update({...model,presentation:'maximized'});assert.equal(events.length,1);assert.equal(a.content.firstChild,child);
 const restored=a.element.querySelector('[aria-label="restore"]');assert.equal(restored.dataset.controlId,'editor/maximize');
 restored.dispatchEvent(new window.Event('click'));assert.equal(events[1].type,'restore');
 a.update({...model,enabled_controls:[]});a.element.querySelector('[aria-label="close"]').dispatchEvent(new window.Event('click'));assert.equal(events.length,2);
 assert.equal(b.model.active,false);assert.throws(()=>a.update({...model,width:10}));
 a.dispose();b.dispose();assert.equal(root.childNodes.length,0);
});

test('keyboard edits honour exact_step and host authority',()=>{
 const events=[],model={id:'gain',kind:'numeric',presentation:'field',mode:'interactive',minimum:0,maximum:2,value:.3,step:1,exact_step:'0.1'};
 const widget=createWidget(svg(),pack(),model,{onEvent:e=>events.push(e)});
 const key=k=>{const e=new window.Event('keydown');Object.defineProperty(e,'key',{value:k});widget.element.dispatchEvent(e);};
 key('ArrowUp');assert.equal(events.at(-1).exact,'0.4');assert.equal(events.at(-1).tick,'4');assert.equal(widget.model.value,.3);
 widget.update({...model,value:.4});key('ArrowDown');assert.equal(events.at(-1).exact,'0.3');
 key('End');assert.equal(events.at(-1).exact,'2');key('Home');assert.equal(events.at(-1).exact,'0');
 widget.update({...model,value:.3,mode:'readonly'});const count=events.length;key('ArrowUp');assert.equal(events.length,count);widget.dispose();
});

test('compact indicators preserve unavailable and disabled artwork',()=>{
 const model={id:'signal',kind:'numeric',presentation:'indicator',mode:'readonly',minimum:0,maximum:1,value:0,show_text:false};
 const widget=createWidget(svg(),pack(),model,{width:32,height:32});
 const lamp=()=>widget.element.querySelector('[data-state]');
 assert.equal(lamp().getAttribute('data-state'),'inactive');assert.equal(lamp().getAttribute('opacity'),'0.2');
 widget.update({...model,value:null});assert.equal(lamp().getAttribute('data-state'),'unavailable');assert.equal(lamp().getAttribute('opacity'),'1');
 widget.update({...model,value:1,mode:'disabled'});assert.equal(lamp().getAttribute('data-state'),'disabled');
 widget.update({...model,value:1});assert.equal(lamp().getAttribute('data-state'),'active');widget.dispose();
});

test('window title clipping survives state changes and resizing',()=>{
 for(const id of ['neutral','aqua','flowchart-basic','benthic','skittles','watercolor','dusk']){
  const root=svg(),instance=createInstance(root,pack(id),'chrome','window',{width:400,height:240});
  const verify=()=>{const clips=[...instance.element.querySelectorAll('[clip-path]')];assert.ok(clips.length);for(const n of clips){const id=n.getAttribute('clip-path').slice(5,-1);assert.ok(root.querySelector('#'+id),id);}};
  verify();instance.setState('active');verify();instance.resize(500,300);verify();instance.setState('normal');verify();instance.dispose();assert.equal(root.childNodes.length,0);
 }
});

test('vertical proposals use artwork height after typography reserve',()=>{
 const p=pack();p.manifest.styles={typography:{caption:{size:24},body:{size:30}}};
 const events=[],widget=createWidget(svg(),p,{id:'level',kind:'numeric',presentation:'slider',orientation:'vertical',minimum:0,maximum:100,value:0,step:1,mode:'interactive'},{width:120,height:200,onEvent:e=>events.push(e)});
 widget.element.getScreenCTM=()=>({inverse:()=>({})});globalThis.DOMPoint=class{constructor(x,y){this.x=x;this.y=y;}matrixTransform(){return this;}};
 const e=new window.Event('pointerdown');Object.defineProperties(e,{clientX:{value:10},clientY:{value:66}});widget.element.dispatchEvent(e);
 assert.equal(events.at(-1).value,50);assert.equal(widget.model.value,0);widget.dispose();delete globalThis.DOMPoint;
});

test('active window titles retain contrast against state artwork',async()=>{
 const {createWindow}=await import('./windows.js'),{resolveStyles,contrast}=await import('./styles.js');
 for(const id of ['neutral','aqua','benthic','skittles','watercolor','dusk']){
  const p=pack(id),root=svg(),win=createWindow(root,p,{id:'window',title:'Readable title',width:400,height:240,active:true});
  assert.ok(contrast(win.element.querySelector('text').getAttribute('fill'),p.manifest.states.chrome.active.fill)>=4.5,id);win.dispose();
 }
});


test('OS and bubble windows use authored titles, contrast and reversible updates',async()=>{
 const {createWindow}=await import('./windows.js'),{resolveStyles,contrast}=await import('./styles.js');
 for(const id of ['neostudio-macos','neostudio-linux','neostudio-vscode','neostudio-lm-studio','bubble-trouble']){
  const p=pack(id),root=svg(),model={id:'os',title:'Workbench',width:400,height:240,active:true};
  const win=createWindow(root,p,model),child=document.createElementNS('http://www.w3.org/2000/svg','text');win.content.appendChild(child);
  for(const active of [false,true]){
   win.update({...model,active});assert.equal(win.content.firstChild,child);
   assert.ok(contrast(win.element.querySelector('text').getAttribute('fill'),resolveStyles(p.manifest).window[active?'active_title_background':'title_background'])>=4.5,id);
   assert.ok([...win.element.querySelectorAll('use')].some(n=>n.getAttribute('href').includes('title_bar')),id);
  }
  const button=win.element.querySelector('[aria-label="maximize"]'),hit=button.querySelector('[data-control-hit]');assert.ok(hit);
  for(const event of ['pointerenter','pointerdown','pointerup'])button.dispatchEvent(new window.Event(event));
  assert.equal(button.querySelector('[data-control-hit]'),hit);
  const prior=win.element.innerHTML,previous=win.model,entry=p.manifest.families.chrome.resize_grip;
  p.manifest.families.chrome.resize_grip={...entry,symbol:'missing-grip'};
  assert.throws(()=>win.update({...model,title:'Invalid repaint'}));
  assert.deepEqual(win.model,previous);assert.equal(win.element.innerHTML,prior);assert.equal(win.content.firstChild,child);
  p.manifest.families.chrome.resize_grip=entry;win.update({...model,presentation:'maximized'});
  assert.ok(win.element.querySelector('[aria-label="restore"]'));assert.equal(win.content.firstChild,child);
  win.dispose();assert.equal(root.childNodes.length,0);
 }
});

test('traffic light fills survive every state and invalid state groups fail',()=>{
 for(const id of ['neostudio-macos','neostudio-vscode','neostudio-lm-studio']){
  const p=pack(id),root=svg();
  for(const [name,colour]of [['title_close','#ff5f57'],['title_minimize','#febc2e'],['title_maximize','#28c840'],['title_restore','#28c840']]){
   const instance=createInstance(root,p,'chrome',name,{width:20,height:20});
   for(const state of ['hover','pressed','active','disabled','inactive']){
    instance.setState(state);const use=instance.element.querySelector('use'),symbol=root.querySelector(use.getAttribute('href'));
    assert.equal(symbol.querySelector('circle').getAttribute('fill'),['disabled','inactive'].includes(state)?'#a5a5a5':colour);
   }
   instance.dispose();
  }
  p.manifest.families.chrome.title_close.state_group='missing';assert.throws(()=>validateArtwork(p.manifest,p.defsText));
 }
});


test('bubble instances retain transitive variants without unrelated pack artwork',()=>{
 const p=pack('bubble-trouble'),root=svg(),instance=createInstance(root,p,'chrome','title_close',{width:20,height:20});
 assert.ok(root.querySelectorAll('symbol').length<10);
 for(const state of ['hover','pressed','active','disabled','normal']){
  instance.setState(state);
  for(const use of root.querySelectorAll('use'))assert.ok(root.querySelector(use.getAttribute('href')));
 }
 instance.dispose();assert.equal(root.childNodes.length,0);
 const desktop=createInstance(root,p,'chrome','desktop',{width:500,height:300});
 for(const use of root.querySelectorAll('use'))assert.ok(root.querySelector(use.getAttribute('href')));
 desktop.dispose();
});

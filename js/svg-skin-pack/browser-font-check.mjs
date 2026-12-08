/** Real Chromium qualification against an exported installed font/skin library. */
import {chromium} from 'playwright-core';
import assert from 'node:assert/strict';
import {createServer} from 'node:http';
import {readFile,mkdir} from 'node:fs/promises';
import path from 'node:path';
const root=path.resolve(process.argv[2]||'../../build/font-verification');
const symbols='▸▾▴◂▶▼▲◀✓✕×−+…→←↑↓↗↘⚠☑☐●○■□⏵⏸⏹⌘⌥⇧⌄⌃';
const server=createServer(async(req,res)=>{
 try {
  if(req.url==='/'){res.setHeader('Content-Type','text/html');res.end('<!doctype html><html><body><svg id="stage" width="1000" height="3500"></svg></body></html>');return;}
  const file=path.resolve(root,'.'+decodeURIComponent(new URL(req.url,'http://localhost').pathname));
  if(!file.startsWith(root+path.sep))throw new Error('outside root');
  res.setHeader('Content-Type',file.endsWith('.js')?'text/javascript':file.endsWith('.ttf')?'font/ttf':file.endsWith('.svg')?'image/svg+xml':'application/json');
  res.end(await readFile(file));
 }catch {res.statusCode=404;res.end();}
});
await new Promise(resolve=>server.listen(0,'127.0.0.1',resolve));
let browser;
try {
 browser=await chromium.launch({headless:true,...(process.env.CHROMIUM_EXECUTABLE?{executablePath:process.env.CHROMIUM_EXECUTABLE}:{})});
 const page=await browser.newPage({viewport:{width:1100,height:3500}});
 const errors=[];page.on('pageerror',e=>errors.push(e.message));
 await page.goto(`http://127.0.0.1:${server.address().port}/`);
 const result=await page.evaluate(async symbols=>{
  const {loadPortableFonts,portableSans,portableMono,portableSerif,SkinRegistry}=await import('/js/loader.js');
  const {resolveStyles}=await import('/js/styles.js');
  const {createWidget}=await import('/js/widgets.js');
  await loadPortableFonts();
  const svg=document.querySelector('#stage');
  const registry=new SkinRegistry();let row=0;
  for(const entry of await registry.discover()) {
   if(entry.profile!=='desktop-instruments-v1')continue;
   const pack=await registry.load(entry.id);
   const backdrop=document.createElementNS('http://www.w3.org/2000/svg','rect');for(const[k,v]of Object.entries({x:10,y:row*90,width:900,height:80,fill:resolveStyles(pack.manifest).palette.canvas}))backdrop.setAttribute(k,v);svg.appendChild(backdrop);
   const widget=createWidget(svg,pack,{id:entry.id,kind:'numeric',presentation:'field',minimum:0,maximum:100,value:42,mode:'readonly',label:entry.id,formatted:symbols},{width:900,height:80});
   widget.element.setAttribute('transform',`translate(10 ${row++*90})`);
  }
  for(const [i,family] of [portableSans,portableMono,portableSerif].entries()) {
   const text=document.createElementNS('http://www.w3.org/2000/svg','text');
   text.id='font-proof-'+i;text.textContent=symbols;text.style.fontFamily=family;
   text.setAttribute('x','10');text.setAttribute('y',String(row++*90));svg.appendChild(text);
  }
  const demoY=(row+1)*90;
  // Exercise the browser's real SVG/FontFace/PNG paths as well as font lookup.
  const {createWindow,createInstance,signedPolarPaths,createPackImage}=await import('/js/loader.js');
  const {validatePng}=await import('/js/materials.js');
  const bubble=await registry.load('bubble-trouble'),events=[];
  const state={id:'qualification',title:'▸ Controlled window',width:500,height:240,active:true};
  const win=createWindow(svg,bubble,state,{onEvent:e=>events.push(e)});
  win.element.setAttribute('transform',`translate(10 ${demoY})`);
  const command=win.element.querySelector('[aria-label="maximize"]');command.dispatchEvent(new MouseEvent('click'));
  if(events.length!==1||events[0].type!=='maximize'||win.model.presentation)throw Error('Window proposal mutated host state');
  win.update({...state,presentation:'maximized'});
  if(events.length!==1||!win.element.querySelector('[aria-label="restore"]'))throw Error('Window restore/update failed');
  const mono=document.createElementNS('http://www.w3.org/2000/svg','text');mono.textContent='Exact -3.250 dB';mono.setAttribute('y','24');mono.style.fontFamily=portableMono;mono.setAttribute('fill','#ffffff');win.content.appendChild(mono);
  win.update({...state,active:false});if(win.content.firstChild!==mono)throw Error('Window lost host content');
  win.element.setAttribute('transform',`translate(10 ${demoY}) scale(2)`);
  const grip=win.element.querySelector('[aria-label="Resize window"]');
  // Synthetic events cannot acquire native pointer capture; test coordinates explicitly.
  grip.setPointerCapture=()=>{};
  grip.dispatchEvent(new PointerEvent('pointerdown',{clientX:100,clientY:1400,pointerId:1}));
  grip.dispatchEvent(new PointerEvent('pointerup',{clientX:120,clientY:1410,pointerId:1}));
  const resized=events.at(-1);if(resized.type!=='resize'||Math.abs(resized.bounds.width-510)>.001||Math.abs(resized.bounds.height-245)>.001)throw Error('Scaled window resize coordinates changed');
  win.element.setAttribute('transform',`translate(10 ${demoY})`);
  const meter=createWidget(svg,bubble,{id:'stereo-left',kind:'numeric',presentation:'segmented',minimum:-54,maximum:0,value:6,peak:12,range_policy:'clamp',show_text:false,orientation:'vertical',segments:18,segment_gap:1,thresholds:[[-54,'connected'],[-18,'running'],[-6,'failed']]},{width:22,height:80});
  meter.element.setAttribute('transform',`translate(550 ${demoY})`);if(meter.element.getAttribute('data-range-state')!=='over')throw Error('Lost overload');
  const canvas=document.createElement('canvas');canvas.width=8;canvas.height=4;const ctx=canvas.getContext('2d');ctx.fillStyle='#603010';ctx.fillRect(0,0,8,4);ctx.fillStyle='#c09050';ctx.fillRect(0,1,8,1);
  const bytes=new Uint8Array(await (await fetch(canvas.toDataURL())).arrayBuffer()),spec={href:'material.png',type:'image/png',width:8,height:4};
  const material={manifest:{resources:{wood:spec}},resources:{wood:await validatePng(spec,bytes)}};
  const image=createPackImage(svg,material,'wood',{width:80,height:80,fit:'tile'});image.element.setAttribute('x','600');image.element.setAttribute('y',String(demoY));
  const paths=signedPolarPaths(Array.from({length:25},(_,i)=>[i*15,i===12?null:Math.cos(i*Math.PI/12)]),1);
  if(!paths.some(p=>p.negative)||!paths.some(p=>!p.negative))throw Error('Lost signed lobe');
  for(const path of paths){const line=document.createElementNS('http://www.w3.org/2000/svg','polyline');line.setAttribute('points',path.points.map(([x,y])=>`${820+x*80},${demoY+80+y*80}`).join(' '));line.setAttribute('fill','none');line.setAttribute('stroke','#3868b8');if(path.negative)line.setAttribute('stroke-dasharray','8 6');svg.appendChild(line);}
  if(!resolveStyles((await registry.load('dusk')).manifest).syntax.roles.keyword)throw Error('Missing semantic style');
  let controlRow=0;
  for(const entry of await registry.discover()){
   if(entry.profile!=='desktop-instruments-v1')continue;
   const pack=await registry.load(entry.id),styles=resolveStyles(pack.manifest),y=demoY+300+controlRow++*150;
   const bg=document.createElementNS('http://www.w3.org/2000/svg','rect');for(const[k,v]of Object.entries({x:10,y,width:900,height:145,fill:styles.palette.canvas}))bg.setAttribute(k,v);svg.appendChild(bg);
   const label=document.createElementNS('http://www.w3.org/2000/svg','text');label.textContent=entry.id+' — normal / hover / pressed / focused / disabled / active / inactive';label.setAttribute('x','16');label.setAttribute('y',y+16);label.setAttribute('fill',styles.palette.text);label.style.fontFamily=portableSans;label.setAttribute('font-size','12');svg.appendChild(label);
   for(const [i,name]of ['title_close','title_minimize','title_maximize','title_restore'].entries())for(const [j,state]of ['normal','hover','pressed','focused','disabled','active','inactive'].entries()){
    const instance=createInstance(svg,pack,'chrome',name,{width:20,height:20,state});instance.element.setAttribute('transform',`translate(${20+j*110} ${y+25+i*28})`);
    const bounds=instance.element.getBBox();if(bounds.width<=0||bounds.height<=0)throw Error(entry.id+' invisible '+name+'/'+state);
   }
  }
  await document.fonts.ready;
  svg.setAttribute('height',String(demoY+300+controlRow*150));
  return {skins:row-3,fonts:[...document.fonts].map(f=>({family:f.family,status:f.status}))};
 },symbols);
 assert.ok(result.skins>=11);assert.equal(result.fonts.length,9);assert.ok(result.fonts.every(f=>f.status==='loaded'));
 const client=await page.context().newCDPSession(page);await client.send('DOM.enable');await client.send('CSS.enable');
 const {root:doc}=await client.send('DOM.getDocument');
 for(let i=0;i<3;i++) {
  const {nodeId}=await client.send('DOM.querySelector',{nodeId:doc.nodeId,selector:'#font-proof-'+i});
  const {fonts}=await client.send('CSS.getPlatformFontsForNode',{nodeId});
  assert.ok(fonts.some(f=>f.familyName.replace(/\s/g,'').includes('NotoSansSymbols2')&&f.isCustomFont&&f.glyphCount>0),JSON.stringify(fonts));
  assert.ok(fonts.every(f=>f.isCustomFont),JSON.stringify(fonts));
 }
 assert.deepEqual(errors,[]);
 await mkdir(path.join(root,'verification'),{recursive:true});
 await page.screenshot({path:path.join(root,'verification/browser-fonts.png'),fullPage:true});
 console.log(JSON.stringify({browser:browser.version(),...result}));
} finally {if(browser)await browser.close();await new Promise(resolve=>server.close(resolve));}

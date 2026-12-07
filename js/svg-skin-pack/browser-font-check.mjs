/** Real Chromium qualification against an exported installed font/skin library. */
import {chromium} from 'playwright-core';
import assert from 'node:assert/strict';
import {createServer} from 'node:http';
import {readFile,mkdir} from 'node:fs/promises';
import path from 'node:path';
const root=path.resolve(process.argv[2]||'../../build/font-verification');
const symbols='▸▾▴◂▶▼▲◀✓✕×−+…→←↑↓↗↘⚠☑☐●○■□⏵⏸⏹⌘⌥⇧';
const server=createServer(async(req,res)=>{
 try {
  if(req.url==='/'){res.setHeader('Content-Type','text/html');res.end('<!doctype html><html><body><svg id="stage" width="1000" height="1800"></svg></body></html>');return;}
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
 const page=await browser.newPage({viewport:{width:1100,height:1800}});
 const errors=[];page.on('pageerror',e=>errors.push(e.message));
 await page.goto(`http://127.0.0.1:${server.address().port}/`);
 const result=await page.evaluate(async symbols=>{
  const {loadPortableFonts,portableSans,portableMono,SkinRegistry}=await import('/js/loader.js');
  const {createWidget}=await import('/js/widgets.js');
  await loadPortableFonts();
  const svg=document.querySelector('#stage');
  const registry=new SkinRegistry();let row=0;
  for(const entry of await registry.discover()) {
   if(entry.profile!=='desktop-instruments-v1')continue;
   const pack=await registry.load(entry.id);
   const widget=createWidget(svg,pack,{id:entry.id,kind:'numeric',presentation:'field',minimum:0,maximum:100,value:42,mode:'readonly',label:entry.id,formatted:symbols},{width:900,height:80});
   widget.element.setAttribute('transform',`translate(10 ${row++*90})`);
  }
  for(const [i,family] of [portableSans,portableMono].entries()) {
   const text=document.createElementNS('http://www.w3.org/2000/svg','text');
   text.id='font-proof-'+i;text.textContent=symbols;text.style.fontFamily=family;
   text.setAttribute('x','10');text.setAttribute('y',String(row++*90));svg.appendChild(text);
  }
  await document.fonts.ready;
  return {skins:row-2,fonts:[...document.fonts].map(f=>({family:f.family,status:f.status}))};
 },symbols);
 assert.ok(result.skins>=11);assert.equal(result.fonts.length,5);assert.ok(result.fonts.every(f=>f.status==='loaded'));
 const client=await page.context().newCDPSession(page);await client.send('DOM.enable');await client.send('CSS.enable');
 const {root:doc}=await client.send('DOM.getDocument');
 for(let i=0;i<2;i++) {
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

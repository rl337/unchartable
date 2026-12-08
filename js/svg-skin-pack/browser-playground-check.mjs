/** A real browser swaps every bundled skin against unchanged host state. */
import {chromium} from 'playwright-core';
import assert from 'node:assert/strict';
import {createServer} from 'node:http';
import {readFile,mkdir} from 'node:fs/promises';
import path from 'node:path';
const root=path.resolve(process.argv[2]||'../../build/site');
const server=createServer(async(req,res)=>{try{const file=path.resolve(root,'.'+new URL(req.url,'http://localhost').pathname);if(!file.startsWith(root+path.sep))throw Error('outside root');res.setHeader('Content-Type',file.endsWith('.js')?'text/javascript':file.endsWith('.html')?'text/html':file.endsWith('.ttf')?'font/ttf':file.endsWith('.svg')?'image/svg+xml':'application/json');res.end(await readFile(file));}catch{res.statusCode=404;res.end();}});
await new Promise(resolve=>server.listen(0,'127.0.0.1',resolve));let browser;
try{
 browser=await chromium.launch({headless:true,...(process.env.CHROMIUM_EXECUTABLE?{executablePath:process.env.CHROMIUM_EXECUTABLE}:{})});
 const page=await browser.newPage({viewport:{width:1500,height:1300}}),errors=[];page.on('pageerror',e=>errors.push(e.message));
 await page.goto(`http://127.0.0.1:${server.address().port}/skin-playground.html`);
 await page.waitForFunction(()=>window.skinPlayground?.ready);
 const ids=await page.locator('#skin-select option').evaluateAll(nodes=>nodes.map(n=>n.value));assert.equal(ids.length,14);
 const original=await page.evaluate(()=>window.skinPlayground.snapshot());
 await mkdir(path.join(root,'verification'),{recursive:true});
 for(const id of ids){
  await page.selectOption('#skin-select',id);await page.waitForFunction(id=>document.querySelector('#desktop').dataset.skin===id&&document.querySelector('#desktop').dataset.ready==='true',id);
  assert.deepEqual(await page.evaluate(()=>window.skinPlayground.snapshot()),original);
  assert.equal(await page.locator('[data-window-id]').count(),5);
  const missing=await page.locator('[clip-path]').evaluateAll(nodes=>nodes.filter(n=>{const id=n.getAttribute('clip-path').match(/^url\(#(.+)\)$/)?.[1];return id&&!document.getElementById(id);}).length);assert.equal(missing,0,id+' missing clip definitions');
  assert.equal(await page.locator('#status').getAttribute('data-error'),'false');
  await page.screenshot({path:path.join(root,'verification',id+'-desktop.png'),fullPage:true});
 }
 // A controlled edit survives a skin replacement and does not alter unrelated data.
 // Widget accessibility is the stable public hook.
 await page.evaluate(()=>{const element=[...document.querySelectorAll('#desktop [role=slider]')].find(e=>e.getAttribute('aria-label')==='Gain');if(!element)throw Error('Gain control missing');element.dispatchEvent(new KeyboardEvent('keydown',{key:'ArrowUp',bubbles:true}));});
 const edited=await page.evaluate(()=>window.skinPlayground.snapshot());assert.equal(edited.gain,-3);
 await page.selectOption('#skin-select','neutral');await page.waitForFunction(()=>document.querySelector('#desktop').dataset.skin==='neutral');assert.deepEqual(await page.evaluate(()=>window.skinPlayground.snapshot()),edited);
 await page.locator('[data-window-id="instruments"] [aria-label="maximize"]').click();assert.equal(await page.locator('[data-window-id="instruments"] [aria-label="restore"]').count(),1);
 await page.locator('[data-window-id="instruments"] [aria-label="restore"]').click();
 await page.locator('[data-window-id="instruments"] [aria-label="minimize"]').click();assert.equal(await page.locator('[data-window-id="instruments"]').count(),0);
 await page.locator('#desktop [aria-label="Measurement bench"]').click();assert.equal(await page.locator('[data-window-id="instruments"]').count(),1);
 assert.deepEqual(errors,[]);console.log(JSON.stringify({skins:ids.length,statePreserved:true,controls:true,screenshots:path.join(root,'verification')}));
}finally{if(browser)await browser.close();await new Promise(resolve=>server.close(resolve));}

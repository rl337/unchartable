/** Controlled window composition. No application state is mutated by gestures. */
import {resolveStyles,contrast} from './styles.js';
import {createInstance} from './loader.js';
import {portableSans,portableMono,portableSerif} from './fonts.js';
export function windowLayout(manifest,state){
 if(!state||typeof state.id!=='string'||!state.id||typeof(state.title??'')!=='string'||!['normal','minimized','maximized'].includes(state.presentation??'normal'))throw new Error('Invalid window state');
 if(['active','focused','resizable'].some(k=>k in state&&typeof state[k]!=='boolean'))throw new Error('Window flags must be booleans');
 const spec=manifest.families.chrome.window,s=resolveStyles(manifest).window,{width,height}=state,minimum=[Math.max(spec.min_width||1,s.minimum_width),Math.max(spec.min_height||1,s.minimum_height)];
 if(![width,height].every((v,i)=>Number.isFinite(v)&&v>=minimum[i]))throw new Error('Window bounds below declared minimum');
 const visible=state.visible_controls??s.controls,enabled=state.enabled_controls??s.controls;
 if(!Array.isArray(visible)||!Array.isArray(enabled)||new Set(visible).size!==visible.length||[...visible,...enabled].some(c=>!s.controls.includes(c)))throw new Error('Invalid window controls');
 const names=s.controls.filter(n=>visible.includes(n)),size=s.control_size,gap=s.gap,margin=s.margin,start=s.side==='left'?margin:width-margin-names.length*(size+gap)+gap;
 if(start<margin||s.title_height<size+2*margin)throw new Error('Window controls do not fit');
 const controls=names.map((name,i)=>{const intent=name==='maximize'&&state.presentation==='maximized'?'restore':name;return {id:state.id+'/'+name,intent,symbol:'title_'+intent,enabled:enabled.includes(name),x:start+i*(size+gap),y:margin,width:size,height:size};});
 const left=s.side==='left'?start+names.length*(size+gap):margin,right=s.side==='left'?width-margin:start-gap,inset=spec.content_inset||{left:margin,top:s.title_height,right:margin,bottom:margin},top=Math.max(inset.top,s.title_height),content={x:inset.left,y:top,width:width-inset.left-inset.right,height:height-top-inset.bottom};
 if(right<=left||Math.min(content.width,content.height)<=0)throw new Error('Window leaves no title/content area');
 return {id:state.id,width,height,minimum,title:{x:left,y:margin,width:right-left,height:s.title_height-2*margin},content,content_visible:(state.presentation??'normal')!=='minimized',controls,resize:{x:width-16,y:height-16,width:16,height:16,enabled:(state.resizable??true)&&(state.presentation??'normal')==='normal'}};
}
export function createWindow(svg,pack,initial,{onEvent=()=>{}}={}){
 const ns='http://www.w3.org/2000/svg';let model=structuredClone(initial),owned=[],drag=null;
 const element=document.createElementNS(ns,'g');svg.appendChild(element);
 const emit=(type,extra={})=>onEvent({id:model.id,type,...extra});
 function paint(){
  const p=windowLayout(pack.manifest,model),styles=resolveStyles(pack.manifest),s=styles.window;
  owned=[];
  const part=(name,w,h,x=0,y=0,state='normal')=>{const c=createInstance(svg,pack,'chrome',name,{width:w,height:h,state});owned.push(c);c.element.setAttribute('transform',`translate(${x} ${y})`);element.appendChild(c.element);return c.element;};
  if(p.content_visible)part('window',p.width,p.height);part(pack.manifest.families.chrome.title_bar?'title_bar':'toolbar',p.width,s.title_height,0,0,model.active?'active':'inactive');
  const text=document.createElementNS(ns,'text'),font=styles.typography.menu;
  const titleBackground=s[model.active?'active_title_background':'title_background'];
  const titleInk=contrast(pack.manifest.tokens.ink,titleBackground)>=4.5?pack.manifest.tokens.ink:contrast('#ffffff',titleBackground)>contrast('#000000',titleBackground)?'#ffffff':'#000000';
  text.textContent=model.title||'';for(const[k,v]of Object.entries({x:p.title.x,y:p.title.y+font.size,'font-size':font.size,'font-family':{'sans-serif':portableSans,monospace:portableMono,serif:portableSerif}[font.family],'font-weight':font.weight,'font-style':font.style,fill:titleInk}))text.setAttribute(k,v);element.appendChild(text);
  if(text.getComputedTextLength&&text.getComputedTextLength()>p.title.width||font.size>p.title.height)throw new Error('Window title exceeds measured bounds');
  for(const c of p.controls){
   const button=part(c.symbol,c.width,c.height,c.x,c.y,c.enabled?(model.active?'normal':'inactive'):'disabled');button.setAttribute('role','button');button.setAttribute('aria-label',c.intent);button.setAttribute('aria-disabled',String(!c.enabled));button.setAttribute('tabindex',c.enabled?'0':'-1');button.dataset.controlId=c.id;
   const hit=document.createElementNS(ns,'rect');for(const[k,v]of Object.entries({x:0,y:0,width:c.width,height:c.height,fill:'transparent','pointer-events':'all','data-control-hit':c.id}))hit.setAttribute(k,v);button.appendChild(hit);
   const control=owned.at(-1),rest=()=>control.setState(c.enabled?(model.active?'normal':'inactive'):'disabled');
   for(const [event,state] of [['pointerenter','hover'],['pointerdown','pressed'],['focus','focused']])button.addEventListener(event,()=>{if(c.enabled)control.setState(state);});
   for(const event of ['pointerleave','pointerup','pointercancel','blur'])button.addEventListener(event,rest);
   button.addEventListener('click',()=>{if(c.enabled)emit(c.intent,{control_id:c.id});});
   button.addEventListener('keydown',e=>{if(c.enabled&&!e.repeat&&['Enter',' '].includes(e.key)){e.preventDefault();emit(c.intent,{control_id:c.id});}});
  }
  const contentNode=document.createElementNS(ns,'svg');for(const[k,v]of Object.entries({...p.content,overflow:'hidden'}))contentNode.setAttribute(k,v);contentNode.setAttribute('data-window-content',model.id);if(p.content_visible)element.appendChild(contentNode);
  if(p.resize.enabled){const r=p.resize,grip=part('resize_grip',r.width,r.height,r.x,r.y);grip.setAttribute('role','button');grip.setAttribute('aria-label','Resize window');grip.setAttribute('tabindex','0');
   const local=e=>{const m=element.getScreenCTM?.();if(!m)return {x:e.clientX,y:e.clientY};const inverse=m.inverse();return {x:inverse.a*e.clientX+inverse.c*e.clientY+inverse.e,y:inverse.b*e.clientX+inverse.d*e.clientY+inverse.f};};
   grip.addEventListener('pointerdown',e=>{drag={...local(e),width:model.width,height:model.height};grip.setPointerCapture?.(e.pointerId);});
   const bounds=e=>{const point=local(e);return {width:Math.max(p.minimum[0],drag.width+point.x-drag.x),height:Math.max(p.minimum[1],drag.height+point.y-drag.y)};};
   grip.addEventListener('pointermove',e=>{if(drag)emit('resize_input',{bounds:bounds(e)});});
   grip.addEventListener('pointerup',e=>{if(drag){const b=bounds(e);drag=null;emit('resize',{bounds:b});}});
   grip.addEventListener('pointercancel',()=>{if(drag){drag=null;emit('cancel');}});
   grip.addEventListener('keydown',e=>{if(['ArrowUp','ArrowDown','ArrowLeft','ArrowRight'].includes(e.key)){e.preventDefault();const step=e.shiftKey?1:8;emit('resize',{bounds:{width:Math.max(p.minimum[0],model.width+(e.key==='ArrowRight'?step:e.key==='ArrowLeft'?-step:0)),height:Math.max(p.minimum[1],model.height+(e.key==='ArrowDown'?step:e.key==='ArrowUp'?-step:0))}});}});
  }
  if(model.focused){const h=p.content_visible?p.height:s.title_height;for(const [x,y,w,h2]of [[0,0,p.width,2],[0,h-2,p.width,2],[0,0,2,h],[p.width-2,0,2,h]]){const clip=document.createElementNS(ns,'svg');for(const[k,v]of Object.entries({x,y,width:w,height:h2,viewBox:`${x} ${y} ${w} ${h2}`,overflow:'hidden'}))clip.setAttribute(k,v);const ring=part('focus_ring',p.width,h,0,0,'focused');clip.appendChild(ring);element.appendChild(clip);}}
  if(content)while(content.firstChild)contentNode.appendChild(content.firstChild);
  return contentNode;
 }
 let content;
 try{content=paint();}catch(e){owned.forEach(x=>x.dispose());element.remove();throw e;}
 return {element,get content(){return content;},get model(){return structuredClone(model);},update(next){windowLayout(pack.manifest,next);if(next.id!==model.id)throw new Error('Window id is immutable');const previous=model,oldOwned=owned,oldNodes=[...element.childNodes];drag=null;model=structuredClone(next);try{const nextContent=paint();oldOwned.forEach(x=>x.dispose());oldNodes.forEach(n=>n.remove());content=nextContent;}catch(error){owned.forEach(x=>x.dispose());for(const n of [...element.childNodes])if(!oldNodes.includes(n))n.remove();owned=oldOwned;model=previous;throw error;}},dispose(){drag=null;owned.forEach(x=>x.dispose());element.remove();}};
}

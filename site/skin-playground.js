/** Host-owned demonstration state; all skin artwork comes through the public loader. */
import {SkinRegistry,loadPortableFonts,portableSans,portableMono,portableSerif,createInstance,createWindow} from './skin-library/js/loader.js';
import {createWidget} from './skin-library/js/widgets.js';
import {resolveStyles,contrast} from './skin-library/js/styles.js';
const ns='http://www.w3.org/2000/svg',svg=document.querySelector('#desktop'),selector=document.querySelector('#skin-select'),status=document.querySelector('#status'),busy=document.querySelector('#busy');
const families={'sans-serif':portableSans,monospace:portableMono,serif:portableSerif};
const registry=new SkinRegistry(),cache=new Map();let pack,styles,owned=[],widgets=[],sequence=0;
const initial=()=>({gain:-3.25,enabled:true,active:'instruments',windows:[
 {id:'files',title:'Workspace',x:24,y:66,width:330,height:540},
 {id:'graph',title:'Signal workspace',x:376,y:66,width:670,height:400},
 {id:'console',title:'Build output',x:24,y:626,width:370,height:300},
 {id:'inspector',title:'Inspector',x:1070,y:66,width:346,height:860},
 {id:'instruments',title:'Measurement bench',x:370,y:446,width:680,height:480},
].map(w=>({...w,presentation:'normal',closed:false}))});
let state=initial();
function node(tag,attrs={},parent=svg){const n=document.createElementNS(ns,tag);for(const[k,v]of Object.entries(attrs))n.setAttribute(k,v);parent.appendChild(n);return n;}
function safe(ink,bg){return contrast(ink,bg)>=4.5?ink:contrast('#ffffff',bg)>contrast('#000000',bg)?'#ffffff':'#000000';}
function label(parent,x,y,value,role='body',ink=styles.palette.text,extra={}){const spec=styles.typography[role],n=node('text',{x,y,'font-family':families[spec.family],'font-size':spec.size,'font-weight':spec.weight,'font-style':spec.style,fill:ink,...extra},parent);n.textContent=value;n.style.whiteSpace='pre';return n;}
function surface(parent,x,y,width,height,fill=styles.palette.canvas){return node('rect',{x,y,width,height,fill},parent);}
function art(parent,family,name,x,y,width,height,appearance='normal'){const item=createInstance(svg,pack,family,name,{width,height,state:appearance});item.element.setAttribute('transform',`translate(${x} ${y})`);parent.appendChild(item.element);owned.push(item);return item.element;}
function button(parent,x,y,w,text,action){const g=node('g',{role:'button',tabindex:0,'aria-label':text},parent);art(g,'chrome','button',x,y,w,32);surface(g,x+4,y+4,w-8,20);label(g,x+12,y+20,text,'menu');g.addEventListener('click',action);g.addEventListener('keydown',e=>{if(['Enter',' '].includes(e.key)){e.preventDefault();action();}});return g;}
function widget(parent,x,y,width,height,model){const item=createWidget(svg,pack,model,{width,height,onEvent:event=>{
 if(model.id==='gain'&&['input','change'].includes(event.type)){
  state.gain=event.value;
  for(const observer of widgets)if(observer.model.id==='gain-observer')observer.update({...observer.model,value:state.gain,formatted:state.gain.toFixed(2)});
  item.update({...model,value:state.gain,formatted:state.gain.toFixed(2)});
  status.textContent=`Host accepted gain ${state.gain.toFixed(2)} dB; observer updated.`;
 }
}});item.element.setAttribute('transform',`translate(${x} ${y})`);parent.appendChild(item.element);owned.push(item);widgets.push(item);return item;}
const numeric=(id,presentation,value,more={})=>({id,kind:'numeric',presentation,minimum:-60,maximum:0,value,step:.25,mode:'readonly',...more});
function files(parent,w,h){
 art(parent,'chrome','toolbar',0,0,w,34);button(parent,8,3,92,'New item',()=>{status.textContent='New item is a demonstration command.';});label(parent,114,24,'Project / demo','caption');
 art(parent,'chrome','text_field',10,46,w-20,32);surface(parent,16,50,w-32,24);label(parent,22,68,'Search workspace…','caption');
 ['▾ Project','  ▾ Sources','    ▸ Engine','    ▸ Interface','  ▾ Resources','    palettes.json','    skin.svg','    README.md'].forEach((text,i)=>{
  const y=94+i*35;art(parent,'chrome','list_item',8,y,w-25,32,i===5?'selected':'normal');surface(parent,12,y+3,w-33,26,i===5?styles.diagram.selection:styles.palette.canvas);label(parent,19,y+22,text,'menu',safe(styles.palette.text,i===5?styles.diagram.selection:styles.palette.canvas));
 });
 art(parent,'chrome','scrollbar_track',w-12,94,10,280);art(parent,'chrome','scrollbar_thumb',w-12,110,10,76);
 label(parent,14,h-28,'8 items · 2 folders expanded','caption');
}
function graph(parent,w,h){
 for(const[i,title]of ['Diagram','Source','Preview'].entries()){art(parent,'chrome','tab',8+i*108,0,104,30,i?'normal':'selected');surface(parent,12+i*108,4,96,22);label(parent,18+i*108,22,title,'menu');}
 const d=styles.diagram;
 node('path',{d:'M 180 100 H 220 Q 236 100 236 116 V 150 Q 236 166 252 166 H 300',fill:'none',stroke:d.edge_colour,'stroke-width':d.edge_width},parent);
 node('path',{d:'M 290 160 L 300 166 L 290 172',fill:'none',stroke:d.edge_colour,'stroke-width':d.edge_width},parent);
 [[18,60,'Input','class','signal: float'],[300,125,'Processor','provider','gain: decimal']].forEach(([x,y,title,role,field])=>{
  node('rect',{x,y,width:180,height:96,rx:d.radius,fill:d.fills[role],stroke:d.border,'stroke-width':d.border_width},parent);
  const ink=safe(d.foreground,d.fills[role]);label(parent,x+12,y+30,title,'card',ink);node('path',{d:`M${x} ${y+44}h180`,stroke:d.separator,'stroke-width':d.border_width},parent);label(parent,x+12,y+70,field,'caption',ink);
 });
 surface(parent,198,105,94,24,d.label_background);label(parent,208,122,'processes','caption',safe(d.foreground,d.label_background));
 label(parent,18,h-50,'Same topology. Same values. Different appearance.','caption');
 for(let i=0;i<6;i++){surface(parent,18+i*36,h-32,28,14,styles.palette.series[i%styles.palette.series.length]);}
 art(parent,'instrument','socket',520,70,28,28,'connected');art(parent,'instrument','plug',560,70,28,28);label(parent,508,126,'Patch ports','caption');
}
function instruments(parent,w,h){
 label(parent,14,24,'INPUT / CONTROLLED VALUE','caption');
 widget(parent,12,42,140,172,numeric('gain','knob',state.gain,{mode:'interactive',minimum:-12,maximum:12,exact_step:'0.25',label:'Gain',formatted:state.gain.toFixed(2),units:'dB'}));
 widget(parent,168,42,140,172,numeric('gain-observer','field',state.gain,{minimum:-12,maximum:12,label:'Observer',formatted:state.gain.toFixed(2),units:'dB'}));
 widget(parent,330,42,132,172,numeric('vu','gauge',-16,{label:'Output',formatted:'-16.00',units:'dBFS'}));
 widget(parent,486,42,126,172,numeric('trim','slider',-8,{orientation:'vertical',label:'Trim',formatted:'-8.00',units:'dB'}));
 label(parent,14,248,'INDEPENDENT STEREO / FIXED DOMAIN −60…0','caption');
 for(const[i,v]of [-12,-24].entries())widget(parent,18+i*46,266,26,96,numeric('stereo-'+i,'segmented',v,{orientation:'vertical',show_text:false,segments:18,segment_gap:1,peak:v+6}));
 label(parent,22,380,'L','caption');label(parent,68,380,'R','caption');
 widget(parent,132,268,36,36,numeric('zero','indicator',0,{minimum:0,maximum:1,show_text:false}));label(parent,126,330,'Zero','caption');
 widget(parent,214,268,36,36,numeric('missing','indicator',null,{minimum:0,maximum:1,show_text:false}));label(parent,202,330,'Missing','caption');
 widget(parent,302,268,36,36,numeric('live','indicator',1,{minimum:0,maximum:1,show_text:false}));label(parent,304,330,'Live','caption');
 art(parent,'instrument','trigger_pad',392,270,64,50,'pressed');label(parent,386,345,'Pressed','caption');
 art(parent,'chrome','toggle',490,272,112,32,state.enabled?'checked':'normal');button(parent,486,322,120,state.enabled?'Disable':'Enable',()=>{state.enabled=!state.enabled;paint();});
}
function consoleView(parent,w,h){
 surface(parent,0,0,w,h,styles.syntax.background);
 const rows=[[['keyword','def '],['name','render'],['operator','(value):']],[['text','    '],['keyword','return '],['name','value '],['operator','+ '],['number','1']],[],[['comment','# Exact text, shared colours']],[['name','render'],['operator','('],['number','42'],['operator',')']]];
 const size=styles.typography.code.size,step=size*styles.typography.code.line_height;
 rows.forEach((tokens,i)=>{const y=24+i*step,emphasized=i===1;if(emphasized)surface(parent,0,y-size,w,step,styles.syntax.emphasis_background);label(parent,8,y,String(i+1),'line_number',emphasized?styles.syntax.emphasis_line_number:styles.syntax.line_number);let x=30;for(const[role,token]of tokens){const t=label(parent,x,y,token,'code',(emphasized?styles.syntax.emphasis_roles:styles.syntax.roles)[role]);x+=t.getComputedTextLength();}});
 label(parent,12,h-22,'✓ Build complete · 42 observations','caption',safe(styles.palette.text,styles.syntax.background));
}
function inspector(parent,w,h){
 label(parent,12,24,'RENDERING CHECKLIST','caption');
 ['Portable fonts','Clipped viewport','Exact values'].forEach((t,i)=>{art(parent,'chrome','checkbox',12,42+i*38,24,24,'checked');label(parent,48,60+i*38,t,'menu');});
 art(parent,'chrome','radio',12,164,24,24,'checked');label(parent,48,182,'SVG output','menu');
 art(parent,'chrome','table_header',10,210,w-20,30);surface(parent,14,214,w-28,22);label(parent,20,232,'Metric','menu');label(parent,190,232,'Value','menu');
 [['Frames','128'],['Peak','−6.25 dB'],['Missing','—'],['Elapsed','00:42']].forEach(([k,v],i)=>{art(parent,'chrome','table_cell',10,244+i*32,w-20,30);surface(parent,14,248+i*32,w-28,22);label(parent,20,265+i*32,k,'menu');label(parent,180,265+i*32,v,'menu');});
 label(parent,12,414,'OBSERVATIONS / 0…100','caption');art(parent,'instrument','plot_frame',10,430,w-20,128);surface(parent,15,435,w-30,118);
 for(let i=1;i<4;i++)node('path',{d:`M20 ${440+i*25}H${w-20}`,stroke:styles.palette.grid,'stroke-width':1},parent);
 const points=Array.from({length:33},(_,i)=>`${20+i*(w-40)/32},${530-50*(.5+.45*Math.sin(i*.45))}`).join(' ');node('polyline',{points,fill:'none',stroke:styles.palette.series[0],'stroke-width':2},parent);
 label(parent,12,588,'Progress is not a measurement','caption');art(parent,'chrome','progress',12,604,w-24,22,'active');
 art(parent,'chrome','text_area',10,652,w-20,78);surface(parent,14,656,w-28,70);label(parent,20,677,'Notes','menu');label(parent,20,701,'▸ State survives a skin swap.','caption');
}
const renderers={files,graph,instruments,console:consoleView,inspector};
function localPoint(e){return new DOMPoint(e.clientX,e.clientY).matrixTransform(svg.getScreenCTM().inverse());}
function onWindow(event){const win=state.windows.find(w=>w.id===event.id);if(!win)return;state.active=win.id;
 if(event.type==='close')win.closed=true;
 else if(event.type==='minimize')win.presentation='minimized';
 else if(event.type==='maximize')win.presentation='maximized';
 else if(event.type==='restore')win.presentation='normal';
 else if(event.type==='resize'){const original=initial().windows.find(w=>w.id===win.id);win.width=Math.max(original.width,Math.min(1440-win.x,event.bounds.width));win.height=Math.max(original.height,Math.min(946-win.y,event.bounds.height));}
 else return;
 paint();
}
function paint(){
 owned.forEach(item=>item.dispose());owned=[];widgets=[];svg.replaceChildren();styles=resolveStyles(pack.manifest);
 surface(svg,0,0,1440,1000);const wallpaper=art(svg,'chrome','desktop',0,0,1440,1000);wallpaper.setAttribute('opacity','.35');
 art(svg,'chrome','menu_bar',0,0,1440,40);surface(svg,8,4,1424,32);label(svg,22,27,'▸ UNCHARTABLE    File    Edit    View    Window','menu');label(svg,1130,27,'LOCAL / 09:41 / READY','menu');
 const order=[...state.windows].sort((a,b)=>(a.id===state.active)-(b.id===state.active));
 for(const win of order){if(win.closed||win.presentation==='minimized')continue;
  const maximized=win.presentation==='maximized',x=maximized?12:win.x,y=maximized?52:win.y,width=maximized?1416:win.width,height=maximized?886:win.height;
  const item=createWindow(svg,pack,{...win,width,height,active:win.id===state.active},{onEvent:onWindow});owned.push(item);item.element.dataset.windowId=win.id;item.element.setAttribute('transform',`translate(${x} ${y})`);
  const content=item.content,cw=Number(content.getAttribute('width')),ch=Number(content.getAttribute('height'));surface(content,0,0,cw,ch);renderers[win.id](content,cw,ch);
  let drag=null;
  item.element.addEventListener('pointerdown',e=>{const p=localPoint(e);if(p.y-y>styles.window.title_height||e.target.closest('[role=button]'))return;drag={x:p.x,y:p.y,wx:win.x,wy:win.y};state.active=win.id;svg.appendChild(item.element);item.element.setPointerCapture(e.pointerId);});
  item.element.addEventListener('pointermove',e=>{if(!drag||maximized)return;const p=localPoint(e);win.x=Math.max(0,Math.min(1440-width,drag.wx+p.x-drag.x));win.y=Math.max(44,Math.min(946-height,drag.wy+p.y-drag.y));item.element.setAttribute('transform',`translate(${win.x} ${win.y})`);});
  item.element.addEventListener('pointerup',()=>{if(drag){drag=null;paint();}});item.element.addEventListener('pointercancel',()=>{drag=null;});
 }
 art(svg,'chrome','taskbar',0,950,1440,50);surface(svg,5,955,1430,40);
 state.windows.forEach((win,i)=>button(svg,14+i*190,961,180,win.title,()=>{win.closed=false;win.presentation='normal';state.active=win.id;paint();}));
 label(svg,1020,982,pack.manifest.id,'caption');
 svg.dataset.skin=pack.manifest.id;svg.dataset.ready='true';status.dataset.error='false';status.textContent=`${pack.manifest.id} · ${owned.length} rendered components · same desktop state`;
 window.skinPlayground={snapshot:()=>structuredClone(state),selectSkin:selectSkin,ready:true};
}
async function selectSkin(id){const request=++sequence;busy.textContent='Loading…';svg.dataset.ready='false';try{if(!cache.has(id))cache.set(id,await registry.load(id));if(request!==sequence)return;pack=cache.get(id);selector.value=id;paint();const url=new URL(location.href);url.searchParams.set('skin',id);history.replaceState(null,'',url);}catch(error){status.dataset.error='true';status.textContent='Could not render skin: '+error.message;throw error;}finally{if(request===sequence)busy.textContent='';}}
selector.addEventListener('change',()=>selectSkin(selector.value).catch(()=>{}));document.querySelector('#reset').addEventListener('click',()=>{state=initial();paint();});

try{await loadPortableFonts();const entries=(await registry.discover()).filter(e=>e.profile==='desktop-instruments-v1');selector.replaceChildren(...entries.map(e=>{const option=document.createElement('option');option.value=e.id;option.textContent=e.id;return option;}));selector.disabled=false;const requested=new URL(location.href).searchParams.get('skin');await selectSkin(entries.some(e=>e.id===requested)?requested:'bubble-trouble');}catch(error){status.dataset.error='true';status.textContent='Unable to start desktop: '+error.message;}

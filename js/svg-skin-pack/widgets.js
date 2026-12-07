import {portableSans} from './fonts.js';
/** Controlled host adapter. Proposals never mutate authoritative model state. */
import { createInstance, SkinPackError } from './loader.js';
const NS='http://www.w3.org/2000/svg';
const presentations={field:'numeric_field',stepper:'stepper',knob:'knob',slider:'slider_track',meter:'meter_track',segmented:'meter_track',gauge:'gauge',indicator:'lamp'};
export function validateModel(model) {
  if(!model || typeof model.id!=='string' || !model.id || !['numeric','choice','boolean','command'].includes(model.kind)) throw new SkinPackError('Invalid widget id/kind');
  if(!['interactive','readonly','disabled'].includes(model.mode || 'readonly')) throw new SkinPackError('Invalid widget mode');
  if(model.kind==='numeric') {
    if(![model.minimum,model.maximum,model.step??1].every(Number.isFinite) || model.minimum>=model.maximum || (model.step??1)<=0) throw new SkinPackError('Invalid numeric domain');
    if(model.value!==null && (!Number.isFinite(model.value) || model.value<model.minimum || model.value>model.maximum)) throw new SkinPackError('Value outside explicit domain');
    if(!['linear','log'].includes(model.mapping||'linear') || (model.mapping==='log' && model.minimum<=0)) throw new SkinPackError('Invalid mapping');
    if(!['horizontal','vertical'].includes(model.orientation||'horizontal')) throw new SkinPackError('Invalid orientation');
    if(!Number.isInteger(model.segments??12) || (model.segments??12)<1 || (model.segments??12)>256) throw new SkinPackError('Invalid segment count');
    if(!Number.isFinite(model.start_angle??-135) || !Number.isFinite(model.sweep??270) || (model.sweep??270)<=0 || (model.sweep??270)>360) throw new SkinPackError('Invalid angular sweep');
    if(model.peak!=null && (!Number.isFinite(model.peak) || model.peak<model.minimum || model.peak>model.maximum)) throw new SkinPackError('Invalid peak');
    let previous=model.minimum;
    for(const threshold of model.thresholds||[]) {
      if(!Array.isArray(threshold) || threshold.length!==2 || !Number.isFinite(threshold[0]) || threshold[0]<previous || threshold[0]>model.maximum || typeof threshold[1]!=='string' || !threshold[1]) throw new SkinPackError('Invalid thresholds');
      previous=threshold[0];
    }
    if(!(model.presentation in presentations)) throw new SkinPackError('Unknown numeric presentation');
  }
  if(model.kind==='boolean' && typeof model.value!=='boolean') throw new SkinPackError('Boolean value required');
  if(model.kind==='choice' && (!Array.isArray(model.options) || !model.options.length || new Set(model.options.map(o=>o.id)).size!==model.options.length || !model.options.some(o=>o.id===model.value))) throw new SkinPackError('Invalid choice options/value');
  return structuredClone(model);
}
export function numericFraction(model,value=model.value) {
  if(value===null)return null;
  let {minimum:lo,maximum:hi}=model;
  if(model.mapping==='log'){lo=Math.log(lo);hi=Math.log(hi);value=Math.log(value);}
  return (value-lo)/(hi-lo);
}
export function createWidget(svg,pack,initial,{width=180,height=140,onEvent=()=>{}}={}) {
  let model=validateModel(initial), instances=[], dragging=false;
  const element=document.createElementNS(NS,'g');svg.appendChild(element);
  const emit=(type,value)=>onEvent({type,id:model.id,value});
  const editable=()=>model.mode==='interactive' && !(model.kind==='numeric' && ['meter','segmented','gauge','indicator'].includes(model.presentation));
  function part(name,w,h,x=0,y=0,state='normal',family='instrument') {
    const instance=createInstance(svg,pack,family,name,{width:w,height:h,state});
    instance.element.setAttribute('transform',`translate(${x} ${y})`);element.appendChild(instance.element);instances.push(instance);return instance;
  }
  function paint() {
    if(!Number.isFinite(width) || !Number.isFinite(height) || width<48 || height<64)throw new SkinPackError('Widget requires at least 48 x 64');
    instances.forEach(i=>i.dispose());instances=[];element.replaceChildren();
    const disabled=model.mode==='disabled', body=height-40;
    let active='active';for(const [boundary,state] of model.thresholds||[]) if(model.value!==null && model.value>=boundary) active=state;
    const state=disabled?'disabled':(model.value===null?'unavailable':model.state||'normal');
    if(model.kind==='numeric') {
      const f=numericFraction(model),kind=model.presentation,vertical=model.orientation==='vertical';
      if(kind==='knob' || kind==='gauge') {
        const size=Math.min(width,body);part(presentations[kind],size,size,(width-size)/2,0,state);
        if(f!==null){const n=part(kind==='knob'?'dial_pointer':'gauge_pointer',size,size,0,0,state);n.element.setAttribute('transform',`translate(${(width-size)/2} 0) rotate(${(model.start_angle??-135)+(model.sweep??270)*f} ${size/2} ${size/2})`);}
      } else {
        const base=part(presentations[kind],width,body,0,0,kind==='indicator'?(f>0?active:'inactive'):state);
        if(kind==='indicator')base.element.setAttribute('opacity',String(.2+.8*(f||0)));
        if(f!==null && kind==='slider')part('slider_thumb',vertical?width:14,vertical?14:body,vertical?0:(width-14)*f,vertical?(body-14)*(1-f):0,state);
        if(f!==null && kind==='meter' && f>0)part('meter_fill',vertical?width:Math.max(1,width*f),vertical?Math.max(1,body*f):body,0,vertical?body*(1-f):0,active);
        if(f!==null && kind==='segmented') {
          const n=model.segments??12;
          if(!Number.isInteger(n)||n<1||n>256)throw new SkinPackError('Invalid segment count');
          for(let i=0;i<n;i++)part('segment',vertical?width:width/n-2,vertical?body/n-2:body,vertical?0:i*width/n,vertical?body-(i+1)*body/n:0,(i+1)/n<=f?active:'inactive');
        }
        if(model.peak!=null && ['meter','segmented','slider'].includes(kind)){const pf=numericFraction(model,model.peak);part('meter_peak',vertical?width:3,vertical?3:body,vertical?0:(width-3)*pf,vertical?(body-3)*(1-pf):0,state);}
      }
    } else if(model.kind==='boolean')part(model.presentation||'checkbox',Math.min(32,body),Math.min(32,body),0,0,model.value?'checked':'normal','chrome');
    else if(model.kind==='choice')part(model.presentation||'dropdown',width,body,0,0,state);
    else part('button',width,Math.max(32,body),0,0,state,'chrome');
    let text=model.kind==='numeric'?(model.value===null?'Unavailable':model.formatted??String(model.value))+(model.units?' '+model.units:''):model.kind==='choice'?model.options.find(o=>o.id===model.value).label:model.label||'';
    for(const [value,y,size] of [[model.label||'',height-36,12],[text,height-18,14]]){const t=document.createElementNS(NS,'text');t.setAttribute('x','0');t.setAttribute('y',String(y+size));t.setAttribute('font-size',String(size));t.setAttribute('font-family',portableSans);t.style.fontSynthesis='none';t.setAttribute('fill',pack.manifest.tokens.ink);t.textContent=value;element.appendChild(t);}
    element.setAttribute('opacity',disabled?'0.45':'1');
    const role=model.kind==='numeric'?(['meter','segmented','gauge','indicator'].includes(model.presentation)?'meter':model.presentation==='field'?'spinbutton':'slider'):model.kind==='boolean'?'checkbox':model.kind==='choice'?'listbox':'button';
    element.setAttribute('role',role);element.setAttribute('aria-label',model.label||model.id);element.setAttribute('tabindex',disabled?'-1':'0');element.setAttribute('aria-disabled',String(disabled));element.setAttribute('aria-readonly',String(!editable()));
    if(model.kind==='numeric'){for(const [key,value] of Object.entries({'aria-valuemin':model.minimum,'aria-valuemax':model.maximum,'aria-valuetext':text})){element.setAttribute(key,String(value));}if(model.value===null)element.removeAttribute('aria-valuenow');else element.setAttribute('aria-valuenow',String(model.value));}
    if(model.kind==='boolean')element.setAttribute('aria-checked',String(model.value));
  }
  function proposed(f) {
    f=Math.max(0,Math.min(1,f));
    let value=model.mapping==='log'?Math.exp(Math.log(model.minimum)+f*Math.log(model.maximum/model.minimum)):model.minimum+f*(model.maximum-model.minimum);
    value=model.minimum+Math.round((value-model.minimum)/(model.step??1))*(model.step??1);
    return Math.max(model.minimum,Math.min(model.maximum,value));
  }
  function pointer(event,type) {
    if(!editable())return;
    if(model.kind==='numeric') {
      const matrix=element.getScreenCTM();if(!matrix)return;
      const point=new DOMPoint(event.clientX,event.clientY).matrixTransform(matrix.inverse());
      emit(type,proposed(model.orientation==='vertical'?1-point.y/(height-40):point.x/width));
    }
  }
  const listeners={
    pointerdown(e){if(!editable())return;dragging=true;element.setPointerCapture?.(e.pointerId);if(model.kind==='command')emit('press',null);else pointer(e,'input');},
    pointermove(e){if(dragging)pointer(e,'input');},
    pointerup(e){if(!dragging)return;dragging=false;element.releasePointerCapture?.(e.pointerId);if(!editable())return;if(model.kind==='command'){emit('release',null);emit('activate',null);}else if(model.kind==='boolean')emit('change',!model.value);else pointer(e,'change');},
    pointercancel(){if(dragging){dragging=false;emit('cancel',null);}},
    keydown(e){if(!editable())return;
      if(model.kind==='numeric' && ['ArrowUp','ArrowRight','ArrowDown','ArrowLeft','Home','End'].includes(e.key)) {e.preventDefault();const value=e.key==='Home'?model.minimum:e.key==='End'?model.maximum:Math.max(model.minimum,Math.min(model.maximum,(model.value??model.minimum)+(['ArrowUp','ArrowRight'].includes(e.key)?1:-1)*(model.step??1)));emit('input',value);emit('change',value);}
      else if(model.kind==='choice' && ['ArrowDown','ArrowUp'].includes(e.key)){e.preventDefault();const i=model.options.findIndex(o=>o.id===model.value),n=model.options.length;emit('change',model.options[(i+(e.key==='ArrowDown'?1:n-1))%n].id);}
      else if(['Enter',' '].includes(e.key)){e.preventDefault();if(model.kind==='boolean')emit('change',!model.value);else if(model.kind==='command')emit('activate',null);}
    },
  };
  for(const [event,listener] of Object.entries(listeners))element.addEventListener(event,listener);
  try {paint();}catch(e){instances.forEach(i=>i.dispose());element.remove();throw e;}
  return {element, get model(){return structuredClone(model);},update(next){const validated=validateModel(next);if(validated.id!==model.id || validated.kind!==model.kind)throw new SkinPackError('Widget id/kind is immutable');model=validated;paint();},resize(w,h){if(!Number.isFinite(w)||!Number.isFinite(h)||w<48||h<64)throw new SkinPackError('Invalid widget size');width=w;height=h;paint();},dispose(){for(const [e,f]of Object.entries(listeners))element.removeEventListener(e,f);instances.forEach(i=>i.dispose());element.remove();}};
}

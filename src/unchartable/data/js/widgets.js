import {numericProposal,numericIncrement} from './numeric.js';
import {portableSans,portableMono,portableSerif} from './fonts.js';
import {resolveStyles} from './styles.js';
/** Controlled host adapter. Proposals never mutate authoritative model state. */
import { createInstance, SkinPackError } from './loader.js';
const NS='http://www.w3.org/2000/svg';
const presentations={field:'numeric_field',stepper:'stepper',knob:'knob',slider:'slider_track',meter:'meter_track',segmented:'meter_track',gauge:'gauge',indicator:'lamp'};
export function validateModel(model) {
  if(!model || typeof model.id!=='string' || !model.id || !['numeric','choice','boolean','command'].includes(model.kind)) throw new SkinPackError('Invalid widget id/kind');
  if(!['interactive','readonly','disabled'].includes(model.mode || 'readonly')) throw new SkinPackError('Invalid widget mode');
  if(model.kind==='numeric') {
    if(![model.minimum,model.maximum,model.step??1].every(Number.isFinite) || model.minimum>=model.maximum || (model.step??1)<=0) throw new SkinPackError('Invalid numeric domain');
    if(model.value!==null && (!Number.isFinite(model.value) || ((model.range_policy??'reject')==='reject' && (model.value<model.minimum || model.value>model.maximum)))) throw new SkinPackError('Value outside explicit domain');
    if(!['linear','log'].includes(model.mapping||'linear') || (model.mapping==='log' && model.minimum<=0)) throw new SkinPackError('Invalid mapping');
    if(!['horizontal','vertical'].includes(model.orientation||'horizontal')) throw new SkinPackError('Invalid orientation');
    if(!Number.isInteger(model.segments??12) || (model.segments??12)<1 || (model.segments??12)>256) throw new SkinPackError('Invalid segment count');
    if(!Number.isFinite(model.start_angle??-135) || !Number.isFinite(model.sweep??270) || (model.sweep??270)<=0 || (model.sweep??270)>360) throw new SkinPackError('Invalid angular sweep');
    if(model.peak!=null && (!Number.isFinite(model.peak) || ((model.range_policy??'reject')==='reject' && (model.peak<model.minimum || model.peak>model.maximum)))) throw new SkinPackError('Invalid peak');
    let previous=model.minimum;
    for(const threshold of model.thresholds||[]) {
      if(!Array.isArray(threshold) || threshold.length!==2 || !Number.isFinite(threshold[0]) || threshold[0]<previous || threshold[0]>model.maximum || typeof threshold[1]!=='string' || !threshold[1]) throw new SkinPackError('Invalid thresholds');
      previous=threshold[0];
    }
    if(!['reject','clamp'].includes(model.range_policy??'reject') || (model.range_policy==='clamp' && !['meter','segmented','gauge','indicator'].includes(model.presentation)))throw new SkinPackError('Invalid range policy');
    if(model.show_text===false && !['meter','segmented','indicator'].includes(model.presentation))throw new SkinPackError('Compact presentation requires a meter or indicator');
    if(!Number.isFinite(model.segment_gap??2)||(model.segment_gap??2)<0)throw new SkinPackError('Invalid segment gap');
    if(model.exact_step!=null||model.step_origin!=null)numericProposal(model.value??model.minimum,model.minimum,model.maximum,model.exact_step??model.step??1,model.step_origin??model.minimum);
    if(!(model.presentation in presentations)) throw new SkinPackError('Unknown numeric presentation');
  }
  if(model.kind==='boolean' && typeof model.value!=='boolean') throw new SkinPackError('Boolean value required');
  if(model.kind==='choice' && (!Array.isArray(model.options) || !model.options.length || new Set(model.options.map(o=>o.id)).size!==model.options.length || !model.options.some(o=>o.id===model.value))) throw new SkinPackError('Invalid choice options/value');
  return structuredClone(model);
}
export function numericFraction(model,value=model.value) {
  if(value===null)return null;
  let {minimum:lo,maximum:hi}=model;value=Math.max(lo,Math.min(hi,value));
  if(model.mapping==='log'){lo=Math.log(lo);hi=Math.log(hi);value=Math.log(value);}
  return (value-lo)/(hi-lo);
}
export function createWidget(svg,pack,initial,{width=180,height=140,onEvent=()=>{}}={}) {
  let model=validateModel(initial), instances=[], dragging=false, artworkHeight=0;
  const element=document.createElementNS(NS,'g');svg.appendChild(element);
  const emit=(type,value)=>{const exact=model.kind==='numeric'&&value!==null?numericProposal(value,model.minimum,model.maximum,model.exact_step??model.step??1,model.step_origin??model.minimum):null;onEvent({type,id:model.id,value:exact?exact.value:value,...(exact?{exact:exact.exact,tick:exact.tick,endpoint:exact.endpoint,step:String(model.exact_step??model.step??1),origin:String(model.step_origin??model.minimum)}:{})});};
  const editable=()=>model.mode==='interactive' && !(model.kind==='numeric' && ['meter','segmented','gauge','indicator'].includes(model.presentation));
  function part(name,w,h,x=0,y=0,state='normal',family='instrument') {
    const instance=createInstance(svg,pack,family,name,{width:w,height:h,state});
    instance.element.setAttribute('transform',`translate(${x} ${y})`);element.appendChild(instance.element);instances.push(instance);return instance;
  }
  function paint() {
    if(!Number.isFinite(width) || !Number.isFinite(height) || width<(model.show_text===false?1:48) || height<(model.show_text===false?1:64))throw new SkinPackError('Widget requires at least 48 x 64');
    instances.forEach(i=>i.dispose());instances=[];element.replaceChildren();
    const typography=resolveStyles(pack.manifest).typography,caption=typography.caption,readout=typography.body;
    const disabled=model.mode==='disabled', body=model.show_text===false?height:height-Math.max(40,caption.size+readout.size+14);if(body<1)throw new SkinPackError('Numeric labels leave no artwork area');artworkHeight=body;
    const zone=value=>{let state='active';for(const [boundary,s] of model.thresholds||[])if(value>=boundary)state=s;return state;};const active=model.value===null?'inactive':zone(model.value);
    const state=disabled?'disabled':(model.value===null?'unavailable':model.state||'normal');
    if(model.kind==='numeric') {
      const f=numericFraction(model),kind=model.presentation,vertical=model.orientation==='vertical';
      if(kind==='knob' || kind==='gauge') {
        const size=Math.min(width,body);part(presentations[kind],size,size,(width-size)/2,0,state);
        if(f!==null){const n=part(kind==='knob'?'dial_pointer':'gauge_pointer',size,size,0,0,state);n.element.setAttribute('transform',`translate(${(width-size)/2} 0) rotate(${(model.start_angle??-135)+(model.sweep??270)*f} ${size/2} ${size/2})`);}
      } else {
        const base=part(presentations[kind],width,body,0,0,kind==='indicator'&&!disabled&&f!==null?(f>0?active:'inactive'):state);
        if(kind==='indicator')base.element.setAttribute('opacity',String(disabled||f===null?1:.2+.8*f));
        if(f!==null && kind==='slider')part('slider_thumb',vertical?width:14,vertical?14:body,vertical?0:(width-14)*f,vertical?(body-14)*(1-f):0,state);
        if(f!==null && kind==='meter' && f>0)part('meter_fill',vertical?width:Math.max(1,width*f),vertical?Math.max(1,body*f):body,0,vertical?body*(1-f):0,active);
        if(f!==null && kind==='segmented') {
          const n=model.segments??12;
          if(!Number.isInteger(n)||n<1||n>256)throw new SkinPackError('Invalid segment count');
          for(let i=0;i<n;i++){const lower=model.mapping==='log'?model.minimum*(model.maximum/model.minimum)**(i/n):model.minimum+(model.maximum-model.minimum)*i/n;part('segment',vertical?width:width/n-(model.segment_gap??2),vertical?body/n-(model.segment_gap??2):body,vertical?0:i*width/n,vertical?body-(i+1)*body/n:0,(i+1)/n<=f?zone(lower):'inactive');}
        }
        if(model.peak!=null && ['meter','segmented','slider'].includes(kind)){const pf=numericFraction(model,model.peak);part('meter_peak',vertical?width:3,vertical?3:body,vertical?0:(width-3)*pf,vertical?(body-3)*(1-pf):0,state);}
      }
    } else if(model.kind==='boolean')part(model.presentation||'checkbox',Math.min(32,body),Math.min(32,body),0,0,model.value?'checked':'normal','chrome');
    else if(model.kind==='choice')part(model.presentation||'dropdown',width,body,0,0,state);
    else part('button',width,Math.max(32,body),0,0,state,'chrome');
    let text=model.kind==='numeric'?(model.value===null?'Unavailable':model.formatted??String(model.value))+(model.units?' '+model.units:''):model.kind==='choice'?model.options.find(o=>o.id===model.value).label:model.label||'';
    if(model.show_text!==false)for(const [value,y,spec] of [[model.label||'',body+4,caption],[text,height-readout.size-4,readout]]){const t=document.createElementNS(NS,'text');t.setAttribute('x','0');t.setAttribute('y',String(y+spec.size));t.setAttribute('font-size',String(spec.size));t.setAttribute('font-family',{'sans-serif':portableSans,monospace:portableMono,serif:portableSerif}[spec.family]);t.setAttribute('font-weight',spec.weight);t.setAttribute('font-style',spec.style);t.style.fontSynthesis='none';t.setAttribute('fill',pack.manifest.tokens.ink);t.textContent=value;element.appendChild(t);if(t.getComputedTextLength&&t.getComputedTextLength()>width)throw new SkinPackError('Numeric readout/label exceeds width');}
    if(model.kind==='numeric'){const state=v=>v===null?'unavailable':v<model.minimum?'under':v>model.maximum?'over':'within';element.setAttribute('data-range-state',state(model.value));element.setAttribute('data-peak-state',state(model.peak??null));}
    element.setAttribute('opacity',disabled?'0.45':'1');
    const role=model.kind==='numeric'?(['meter','segmented','gauge','indicator'].includes(model.presentation)?'meter':model.presentation==='field'?'spinbutton':'slider'):model.kind==='boolean'?'checkbox':model.kind==='choice'?'listbox':'button';
    element.setAttribute('role',role);element.setAttribute('aria-label',model.label||model.id);element.setAttribute('tabindex',disabled?'-1':'0');element.setAttribute('aria-disabled',String(disabled));element.setAttribute('aria-readonly',String(!editable()));
    if(model.kind==='numeric'){for(const [key,value] of Object.entries({'aria-valuemin':model.minimum,'aria-valuemax':model.maximum,'aria-valuetext':text})){element.setAttribute(key,String(value));}if(model.value===null)element.removeAttribute('aria-valuenow');else element.setAttribute('aria-valuenow',String(model.value));}
    if(model.kind==='boolean')element.setAttribute('aria-checked',String(model.value));
  }
  function proposed(f) {
    f=Math.max(0,Math.min(1,f));
    let value=model.mapping==='log'?Math.exp(Math.log(model.minimum)+f*Math.log(model.maximum/model.minimum)):model.minimum+f*(model.maximum-model.minimum);
    return numericProposal(value,model.minimum,model.maximum,model.exact_step??model.step??1,model.step_origin??model.minimum).value;
  }
  function pointer(event,type) {
    if(!editable())return;
    if(model.kind==='numeric') {
      const matrix=element.getScreenCTM();if(!matrix)return;
      const point=new DOMPoint(event.clientX,event.clientY).matrixTransform(matrix.inverse());
      emit(type,proposed(model.orientation==='vertical'?1-point.y/artworkHeight:point.x/width));
    }
  }
  const listeners={
    pointerdown(e){if(!editable())return;dragging=true;element.setPointerCapture?.(e.pointerId);if(model.kind==='command')emit('press',null);else pointer(e,'input');},
    pointermove(e){if(dragging)pointer(e,'input');},
    pointerup(e){if(!dragging)return;dragging=false;element.releasePointerCapture?.(e.pointerId);if(!editable())return;if(model.kind==='command'){emit('release',null);emit('activate',null);}else if(model.kind==='boolean')emit('change',!model.value);else pointer(e,'change');},
    pointercancel(){if(dragging){dragging=false;emit('cancel',null);}},
    keydown(e){if(!editable())return;
      if(model.kind==='numeric' && ['ArrowUp','ArrowRight','ArrowDown','ArrowLeft','Home','End'].includes(e.key)) {e.preventDefault();const value=e.key==='Home'?model.minimum:e.key==='End'?model.maximum:numericIncrement(model.value??model.minimum,model.exact_step??model.step??1,['ArrowUp','ArrowRight'].includes(e.key)?1:-1);emit('input',value);emit('change',value);}
      else if(model.kind==='choice' && ['ArrowDown','ArrowUp'].includes(e.key)){e.preventDefault();const i=model.options.findIndex(o=>o.id===model.value),n=model.options.length;emit('change',model.options[(i+(e.key==='ArrowDown'?1:n-1))%n].id);}
      else if(['Enter',' '].includes(e.key)){e.preventDefault();if(model.kind==='boolean')emit('change',!model.value);else if(model.kind==='command')emit('activate',null);}
    },
  };
  for(const [event,listener] of Object.entries(listeners))element.addEventListener(event,listener);
  try {paint();}catch(e){instances.forEach(i=>i.dispose());element.remove();throw e;}
  return {element, get model(){return structuredClone(model);},update(next){const validated=validateModel(next);if(validated.id!==model.id || validated.kind!==model.kind)throw new SkinPackError('Widget id/kind is immutable');model=validated;paint();},resize(w,h){if(!Number.isFinite(w)||!Number.isFinite(h)||w<(model.show_text===false?1:48)||h<(model.show_text===false?1:64))throw new SkinPackError('Invalid widget size');width=w;height=h;paint();},dispose(){for(const [e,f]of Object.entries(listeners))element.removeEventListener(e,f);instances.forEach(i=>i.dispose());element.remove();}};
}

/** Semantic pack styles. Equivalent to unchartable.skin_styles. */
export const syntaxAliases={entity:'name',punctuation:'operator',plain:'text'};
const roles=['text','comment','keyword','string','number','operator','name','constant','error'];
const textRoles=['body','title','subtitle','menu','caption','source','axis','legend','diagram','card','code','line_number'];
export function contrast(a,b){const lum=c=>[1,3,5].map(i=>parseInt(c.slice(i,i+2),16)/255).reduce((s,v,i)=>s+(v<=.04045?v/12.92:((v+.055)/1.055)**2.4)*[.2126,.7152,.0722][i],0);const x=lum(a),y=lum(b);return (Math.max(x,y)+.05)/(Math.min(x,y)+.05);}
function blend(a,b,t){return '#'+[1,3,5].map(i=>Math.floor(parseInt(a.slice(i,i+2),16)+(parseInt(b.slice(i,i+2),16)-parseInt(a.slice(i,i+2),16))*t+.5).toString(16).padStart(2,'0')).join('');}
function readable(c,b){const target=contrast('#000000',b)>=contrast('#ffffff',b)?'#000000':'#ffffff';for(let i=0;i<=100;i++){const v=blend(c,target,i/100);if(contrast(v,b)>=4.5)return v;}return target;}
const object=v=>v&&typeof v==='object'&&!Array.isArray(v);
function merge(base,other){if(!object(other)||Object.keys(other).some(k=>!Object.hasOwn(base,k)))throw new Error('Unknown skin style role');const result=structuredClone(base);for(const [k,v]of Object.entries(other))result[k]=object(base[k])?merge(base[k],v):v;return result;}
const colour=c=>{if(typeof c!=='string'||!/^#[0-9a-fA-F]{6}$/.test(c))throw new Error('Invalid style colour');};
export function resolveStyles(raw){
 const t=raw.tokens,p=raw.palette||{canvas:t.surface,text:t.ink,grid:t.edge_idle,series:['accent','selected','edge_live','ink','edge_idle','surface'].map(k=>t[k])};
 const typography=Object.fromEntries(textRoles.map(r=>[r,{family:['code','line_number'].includes(r)?'monospace':'sans-serif',size:r==='title'?22:['caption','source','line_number'].includes(r)?12:['subtitle','code'].includes(r)?16:14,weight:400,style:'normal',line_height:1.6,fallback:['symbols']}]));
 const syntax=Object.fromEntries(roles.map((r,i)=>[r,[p.text,p.grid,p.series[0],p.series[2],p.series[3],p.text,p.series[1],p.series[1],p.series[0]][i]]));
 const defaults={window:{controls:['minimize','maximize','close'],side:'right',control_size:20,gap:4,margin:4,title_height:32,minimum_width:160,minimum_height:80,title_background:raw.states?.chrome?.inactive?.fill||p.canvas,active_title_background:raw.states?.chrome?.active?.fill||p.canvas},typography,syntax:{background:p.canvas,emphasis_background:p.canvas,emphasis:p.series[0],line_number:p.grid,continuation:p.text,roles:syntax},diagram:{foreground:p.text,background:p.canvas,border:p.grid,edge_colour:p.text,accent:p.series[0],stroke_width:1.8,border_width:1,edge_width:3,radius:5,separator:p.grid,label_background:p.canvas,selection:t.selected,fills:Object.fromEntries(['process','decision','terminator','input','subroutine','class','interface','provider','group','region'].map(r=>[r,p.canvas]))},palette:{canvas:p.canvas,text:p.text,muted:p.grid,grid:p.grid,series:p.series,regions:p.series,continuous:[[0,p.series[0]],[1,p.series.at(-1)]],missing:p.grid,emphasis:p.series[0]}};
 const result=merge(defaults,raw.styles||{});
 for(const key of ['title_background','active_title_background'])if(!/^#[0-9a-fA-F]{6}$/.test(result.window[key]))throw new Error('Invalid style colour');
 const w=result.window;if(!['left','right'].includes(w.side)||!Array.isArray(w.controls)||new Set(w.controls).size!==w.controls.length||w.controls.some(c=>!['close','minimize','maximize'].includes(c)))throw new Error('Invalid window controls');
 for(const [k,v]of Object.entries(w))if(!['controls','side','title_background','active_title_background'].includes(k)&&(!Number.isFinite(v)||v<0||v>4096))throw new Error('Invalid window metrics');if(w.control_size<1)throw new Error('Invalid window metrics');
 for(const [role,s]of Object.entries(result.typography)){
  if(!['sans-serif','monospace','serif'].includes(s.family)||!['normal','italic'].includes(s.style)||JSON.stringify(s.fallback)!=='["symbols"]')throw new Error('Unsupported portable typography family/style/fallback');
  if(s.family==='serif'&&![400,700].includes(s.weight))throw new Error('Packaged serif supports 400/700');
  if(['code','line_number'].includes(role)&&(s.family!=='monospace'||s.style!=='normal'||s.weight!==400))throw new Error('Code roles require upright regular monospace metrics');
  for(const [k,lo,hi]of [['size',8,72],['weight',100,900],['line_height',1,3]])if(!Number.isFinite(s[k])||s[k]<lo||s[k]>hi||(k==='weight'&&!Number.isInteger(s[k])))throw new Error('Invalid typography metric');
 }
 for(const [k,v]of Object.entries(result.diagram)){
  if(k==='fills')Object.values(v).forEach(colour);
  else if(['stroke_width','border_width','edge_width','radius'].includes(k)){if(!Number.isFinite(v)||v<(k==='radius'?0:.5)||v>{stroke_width:3.5,border_width:4,edge_width:5,radius:32}[k])throw new Error('Invalid diagram metric');}
  else colour(v);
 }
 for(const [k,v]of Object.entries(result.palette)){
  if(['series','regions'].includes(k)){if(!Array.isArray(v)||!v.length)throw new Error('Empty categorical palette');v.forEach(colour);}
  else if(k==='continuous'){if(!Array.isArray(v)||v.length<2)throw new Error('Continuous scale requires stops');let previous=-1;for(const s of v){if(!Array.isArray(s)||s.length!==2||!Number.isFinite(s[0])||s[0]<=previous||s[0]>1)throw new Error('Invalid continuous stops');previous=s[0];colour(s[1]);}if(v[0][0]!==0||v.at(-1)[0]!==1)throw new Error('Continuous stops must span 0..1');}
  else colour(v);
 }
 const syn=result.syntax;for(const [k,v]of Object.entries(syn))(k==='roles'?Object.values(v):[v]).forEach(colour);
 for(const role of ['line_number','continuation'])syn['emphasis_'+role]=readable(syn[role],syn.emphasis_background);
 syn.emphasis_marker=readable(syn.emphasis,syn.emphasis_background);
 syn.emphasis_roles=Object.fromEntries(Object.entries(syn.roles).map(([r,c])=>[r,readable(c,syn.emphasis_background)]));
 syn.roles=Object.fromEntries(Object.entries(syn.roles).map(([r,c])=>[r,readable(c,syn.background)]));
 for(const r of ['line_number','continuation','emphasis'])syn[r]=readable(syn[r],syn.background);
 return result;
}
export function continuousColour(styles,value,minimum,maximum){
 if(!Number.isFinite(minimum)||!Number.isFinite(maximum)||minimum>=maximum)throw new Error('Invalid colour-scale domain');
 const p=styles.palette;if(value===null)return p.missing;if(!Number.isFinite(value))throw new Error('Invalid colour-scale value');
 const f=Math.max(0,Math.min(1,(value-minimum)/(maximum-minimum)));
 for(let i=1;i<p.continuous.length;i++){const [a,ca]=p.continuous[i-1],[b,cb]=p.continuous[i];if(f<=b)return blend(ca,cb,(f-a)/(b-a));}
}

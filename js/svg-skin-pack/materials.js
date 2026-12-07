/** Explicit packaged PNG capability, decoded before a pack is returned. */
export function validateResources(resources={}){
 if(!resources||Array.isArray(resources)||typeof resources!=='object'||Object.keys(resources).length>64)throw new Error('Invalid resources');
 for(const [name,s]of Object.entries(resources)){
  if(!name||!s||Object.keys(s).sort().join(',')!=='height,href,type,width')throw new Error('Invalid image declaration');
  if(typeof s.href!=='string'||!s.href.endsWith('.png')||/[\\:%?#]/.test(s.href)||s.href.startsWith('/')||s.href.split('/').includes('..'))throw new Error('Invalid image path');
  if(s.type!=='image/png'||![s.width,s.height].every(v=>Number.isInteger(v)&&v>0&&v<=4096)||s.width*s.height>4194304)throw new Error('Invalid image dimensions');
 }
}
function crc(bytes){let c=0xffffffff;for(const b of bytes){c^=b;for(let k=0;k<8;k++)c=(c>>>1)^((c&1)?0xedb88320:0);}return (c^0xffffffff)>>>0;}
export async function validatePng(spec,input){
 const b=input instanceof Uint8Array?input:new Uint8Array(input),v=new DataView(b.buffer,b.byteOffset,b.byteLength);
 if(b.length<33||b.length>2097152||[137,80,78,71,13,10,26,10].some((x,i)=>b[i]!==x))throw new Error('Invalid bounded PNG');
 let pos=8,header=false,end=false,channels=0,idat=[];
 while(pos<b.length){
  if(pos+12>b.length)throw new Error('Truncated PNG');const n=v.getUint32(pos),type=String.fromCharCode(...b.slice(pos+4,pos+8));
  if(pos+12+n>b.length||crc(b.subarray(pos+4,pos+8+n))!==v.getUint32(pos+8+n))throw new Error('Invalid PNG CRC');
  if(!header&&type!=='IHDR')throw new Error('Missing PNG header');
  if(type==='IHDR'){
   if(header||n!==13||v.getUint32(pos+8)!==spec.width||v.getUint32(pos+12)!==spec.height||b[pos+16]!==8||![2,6].includes(b[pos+17])||b[pos+18]||b[pos+19]||b[pos+20])throw new Error('Unsupported PNG encoding');
   header=true;channels=b[pos+17]===2?3:4;
  }else if(type==='IDAT')idat.push(b.slice(pos+8,pos+8+n));
  else if(type==='IEND'){if(n||pos+12!==b.length)throw new Error('Invalid PNG end');end=true;}
  else if(type[0]===type[0].toUpperCase()&&type!=='PLTE')throw new Error('Unsupported PNG critical chunk');
  pos+=12+n;
 }
 if(!end||!idat.length)throw new Error('Incomplete PNG');
 const reader=new Blob(idat).stream().pipeThrough(new DecompressionStream('deflate')).getReader(),expected=(spec.width*channels+1)*spec.height;let count=0;
 try{while(true){const {value,done}=await reader.read();if(done)break;for(let i=0;i<value.length;i++)if((count+i)%(spec.width*channels+1)===0&&value[i]>4)throw new Error('Invalid PNG filter');count+=value.length;if(count>expected)throw new Error('PNG pixel budget exceeded');}}finally{await reader.cancel();}
 if(count!==expected)throw new Error('Invalid PNG scanlines');return b.slice();
}
export async function loadMaterials(manifest,read){
 validateResources(manifest.resources||{});const result={};let total=0;
 for(const [name,s]of Object.entries(manifest.resources||{})){const b=await validatePng(s,await read(s.href));total+=b.length;if(total>8388608)throw new Error('Pack image budget exceeded');result[name]=b;}
 return result;
}
export function createPackImage(svg,pack,name,{width,height,fit='contain'}={}){
 const spec=pack.manifest.resources?.[name],bytes=pack.resources?.[name];
 if(!spec||!bytes||![width,height].every(v=>Number.isFinite(v)&&v>0)||!['stretch','contain','cover','tile'].includes(fit))throw new Error('Invalid image resource/fit/bounds');
 const ns='http://www.w3.org/2000/svg',element=document.createElementNS(ns,'svg');element.setAttribute('width',width);element.setAttribute('height',height);element.setAttribute('overflow','hidden');
 let binary='';for(let i=0;i<bytes.length;i+=8192)binary+=String.fromCharCode(...bytes.subarray(i,i+8192));const uri='data:image/png;base64,'+btoa(binary);
 const put=(x,y,w,h)=>{const image=document.createElementNS(ns,'image');for(const[k,v]of Object.entries({x,y,width:w,height:h,href:uri,preserveAspectRatio:'none'}))image.setAttribute(k,v);element.appendChild(image);};
 if(fit==='tile'){if(Math.ceil(width/spec.width)*Math.ceil(height/spec.height)>10000)throw new Error('Too many image tiles');for(let y=0;y<height;y+=spec.height)for(let x=0;x<width;x+=spec.width)put(x,y,spec.width,spec.height);}
 else{const scale=(fit==='cover'?Math.max:Math.min)(width/spec.width,height/spec.height),w=fit==='stretch'?width:spec.width*scale,h=fit==='stretch'?height:spec.height*scale;put((width-w)/2,(height-h)/2,w,h);}
 svg.appendChild(element);return {element,dispose(){element.remove();}};
}

/** Decimal ticks for recoverable controlled proposals; no accumulated float edits. */
function decimal(value) {
 const source=String(value).replace(/^([+-]?)\./,(_,sign)=>sign+'0.');if(source.length>256)throw new Error('Decimal precision exceeds limit');
 const match=source.match(/^([+-]?)(\d+)(?:\.(\d*))?(?:e([+-]?\d+))?$/i);
 if(!match)throw new Error('Invalid decimal proposal');
 const scale=(match[3]||'').length-Number(match[4]||0);
 if(Math.abs(scale)>100)throw new Error('Decimal scale exceeds 100');
 return {n:BigInt((match[1]==='-'?'-':'')+match[2]+(match[3]||'')),scale};
}
const floorDiv=(a,b)=>a/b-(a<0n&&a%b!==0n?1n:0n);
export function numericProposal(value,minimum,maximum,step='1',origin=minimum) {
 const parts=[value,minimum,maximum,step,origin].map(decimal),scale=Math.max(0,...parts.map(p=>p.scale));
 const [v,lo,hi,s,o]=parts.map(p=>p.n*10n**BigInt(scale-p.scale));
 if(lo>=hi||s<=0n)throw new Error('Invalid proposal domain/step');
 let result=v<=lo?lo:v>=hi?hi:o+floorDiv(2n*(v-o)+s,2n*s)*s;
 result=result<lo?lo:result>hi?hi:result;
 const sign=result<0n?'-':'',digits=(result<0n?-result:result).toString().padStart(scale+1,'0');
 const exact=scale?(sign+digits.slice(0,-scale)+'.'+digits.slice(-scale)).replace(/\.?0+$/,''):sign+digits;
 return {value:Number(exact),exact:result===0n?'0':exact,tick:(result-o)%s===0n?((result-o)/s).toString():null,endpoint:result===lo?'minimum':result===hi?'maximum':null};
}

/** Add one keyboard step in decimal space before domain/tick quantization. */
export function numericIncrement(value,step,direction) {
 if(direction!==1&&direction!==-1)throw new Error('Invalid increment direction');
 const parts=[value,step].map(decimal),scale=Math.max(0,...parts.map(p=>p.scale));
 const [v,s]=parts.map(p=>p.n*10n**BigInt(scale-p.scale));
 if(s<=0n)throw new Error('Invalid increment step');
 const result=v+BigInt(direction)*s,sign=result<0n?'-':'';
 const digits=(result<0n?-result:result).toString().padStart(scale+1,'0');
 return scale?sign+digits.slice(0,-scale)+'.'+digits.slice(-scale):sign+digits;
}

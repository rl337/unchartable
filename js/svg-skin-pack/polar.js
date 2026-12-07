/** Geometry convention shared with unchartable.signed_polar. */
export function signedPolarPaths(samples,maximum,{units='degrees',origin=-90,clockwise=true}={}){
 if(!Number.isFinite(maximum)||maximum<=0||!['degrees','radians'].includes(units)||!Number.isFinite(origin)||typeof clockwise!=='boolean')throw new Error('Invalid polar domain/orientation');
 const values=samples.map(([angle,value])=>{if(!Number.isFinite(angle)||(value!==null&&(!Number.isFinite(value)||Math.abs(value)>maximum)))throw new Error('Invalid signed polar sample');const a=origin*Math.PI/180+(units==='degrees'?angle*Math.PI/180:angle)*(clockwise?1:-1);return value===null?null:[value,[Math.abs(value)/maximum*Math.cos(a),Math.abs(value)/maximum*Math.sin(a)]];});
 let contiguous=false;const paths=[],segment=(negative,a,b)=>{const p=paths.at(-1);if(contiguous&&p&&p.negative===negative&&p.points.at(-1).every((v,i)=>v===a[i]))p.points.push(b);else paths.push({negative,points:[a,b]});contiguous=true;};
 for(let i=1;i<values.length;i++){const a=values[i-1],b=values[i];if(a===null||b===null){contiguous=false;continue;}if(a[0]*b[0]<0){segment(a[0]<0,a[1],[0,0]);segment(b[0]<0,[0,0],b[1]);}else segment(a[0]<0||b[0]<0,a[1],b[1]);}return paths;
}

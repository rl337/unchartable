/** Skin catalogue discovery. Hosts own search URLs and ZIP/file capabilities. */
import { loadPack, SkinPackError } from './loader.js';
const SCHEMA='svg-skin-catalog/v1';
function relative(path) {
  if(typeof path!=='string'||!path||path.includes('\\')||path.includes('%')||path.startsWith('/')||path.split('/').includes('..')||/[?#:]/.test(path))throw new SkinPackError('Invalid catalogue relative path');
  return path;
}
export class SkinRegistry {
  constructor({searchUrls=[],bundledUrl=new URL('../skins/',import.meta.url).href,fetch:fetcher=globalThis.fetch,unzip}={}) {
    if(!Array.isArray(searchUrls))throw new SkinPackError('searchUrls must be an array');
    this.searchUrls=[...searchUrls];this.bundledUrl=bundledUrl;this.fetcher=fetcher===globalThis.fetch?fetcher.bind(globalThis):fetcher;this.unzip=unzip;this.local=new Map();
  }
  async catalog(source) {
    const location=new URL(source,globalThis.document?.baseURI||import.meta.url);
    if(!['https:','http:'].includes(location.protocol))throw new SkinPackError('Browser catalogues require HTTP(S); register local files with addPack');
    const url=location.href.endsWith('.json')?location.href:location.href.replace(/\/?$/,'/')+'skins.json';
    const response=await this.fetcher(url);if(!response.ok)throw new SkinPackError(`Cannot fetch skin catalogue: ${url}`);
    const raw=await response.json();
    if(raw?.schema!==SCHEMA||!Array.isArray(raw.skins))throw new SkinPackError('Invalid skin catalogue schema');
    const seen=new Set();return raw.skins.map(entry=>{
      if(!entry||typeof entry.id!=='string'||!entry.id||seen.has(entry.id))throw new SkinPackError('Invalid or duplicate catalogue ID');
      seen.add(entry.id);return {id:entry.id,location:new URL(relative(entry.href),url).href,source,profile:entry.profile??null};
    });
  }
  async discover() {
    const result=new Map([...this.local].map(([id,pack])=>[id,{id,source:'local',location:null,profile:pack.manifest.profile??null}]));
    for(const source of [...this.searchUrls,...(this.bundledUrl?[this.bundledUrl]:[])])
      for(const entry of await this.catalog(source))if(!result.has(entry.id))result.set(entry.id,entry);
    return [...result.values()];
  }
  async addPack(fileOrDirectory,{unzip=this.unzip}={}) {
    // A File/Blob needs the host's unzip. FileSystemDirectoryHandle is read explicitly.
    let pack;
    if(fileOrDirectory?.kind==='directory' && fileOrDirectory.getFileHandle) {
      const readFile=async path=>{let handle=fileOrDirectory;const pieces=relative(path).split('/');for(const name of pieces.slice(0,-1))handle=await handle.getDirectoryHandle(name);return (await handle.getFileHandle(pieces.at(-1))).getFile();};
      const manifest=await (await readFile('manifest.json')).text(),raw=JSON.parse(manifest),defs=await (await readFile(raw.defs_href)).text();
      const files={'manifest.json':manifest,[raw.defs_href]:defs};
      for(const spec of Object.values(raw.resources||{}))files[spec.href]=new Uint8Array(await (await readFile(spec.href)).arrayBuffer());
      pack=await loadPack(new Blob(),{unzip:async()=>files});
    } else pack=await loadPack(fileOrDirectory,{unzip});
    this.local.set(pack.manifest.id,pack);return pack;
  }
  async load(id) {
    if(id.startsWith('builtin:')) {
      if(!this.bundledUrl)throw new SkinPackError('Bundled skins disabled');
      const key=id.slice(8),entry=(await this.catalog(this.bundledUrl)).find(s=>s.id===key);
      if(!entry)throw new SkinPackError(`Unknown bundled skin: ${key}`);return this.loadEntry(entry);
    }
    if(this.local.has(id))return this.local.get(id);
    const entry=(await this.discover()).find(s=>s.id===id);
    if(!entry)throw new SkinPackError(`Unknown skin: ${id}`);return this.loadEntry(entry);
  }
  async loadEntry(entry) {
    let pack;
    if(/\.(zip|skinpack)$/i.test(new URL(entry.location).pathname)) {
      const response=await this.fetcher(entry.location);if(!response.ok)throw new SkinPackError('Cannot fetch skin archive');
      pack=await loadPack(await response.blob(),{unzip:this.unzip});
    } else pack=await loadPack(entry.location,{fetch:this.fetcher});
    if(pack.manifest.id!==entry.id)throw new SkinPackError('Catalogue ID differs from manifest');return pack;
  }
}

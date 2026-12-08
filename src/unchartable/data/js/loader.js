export {signedPolarPaths} from './polar.js';
export {windowLayout,createWindow} from './windows.js';
import {validateResources,loadMaterials} from './materials.js';
export {createPackImage} from './materials.js';
import {resolveStyles} from './styles.js';
export {resolveStyles,continuousColour,syntaxAliases} from './styles.js';
export {numericProposal} from './numeric.js';
/**
 * SVG Skin Pack v1 — framework-independent browser loader (MVP).
 *
 * Hosts load a pack from an HTTP(S) directory URL or a ZIP/File/Blob, validate
 * the manifest, and instantiate named symbols. Non-conformant packs cannot be
 * used: loadPack rejects them. Layout, events, and a11y stay with the host.
 *
 * Schema SoT: Unchartable docs/requirements/svg-skin-pack.md
 */

const SCHEMA = 'svg-skin-pack/v1';
const FIT_MODES = new Set(['stretch', 'nine_slice', 'tile', 'none']);
const REQUIRED_TOKENS = ['surface', 'ink', 'accent', 'selected', 'edge_idle', 'edge_live'];
const CHROME_BASIC_SYMBOLS = ['window', 'button'];
const BISCUITBOX_MIN_SYMBOLS = ['window', 'button', 'launcher'];
const FLOWCHART_SYMBOLS = ['process', 'decision', 'terminator', 'input', 'subroutine'];
const GLYPH_SYMBOLS = ['chamber', 'door', 'dive', 'bead', 'plaque', 'badge'];
const FRONTIER_STATES = ['idle', 'recent', 'occupied', 'running', 'failed'];
const PROFILE_CHROME_BASIC = 'chrome-basic';
const PROFILE_BISCUITBOX_DESKTOP_V1 = 'biscuitbox-desktop-v1';
const PROFILE_JUNE_BUBBLE_TROUBLE = 'june-bubble-trouble';
const HEX = /^#[0-9a-fA-F]{6}$/;
const EVENT_HANDLER_ATTR = /\bon\s*[a-z]+\s*=/i;
const JS_PROTOCOL = /javascript\s*:/i;

export class SkinPackError extends Error {
  constructor(message) {
    super(message);
    this.name = 'SkinPackError';
  }
}

function assertPositiveInt(value, label) {
  if (!Number.isInteger(value) || value < 1) {
    throw new SkinPackError(`${label} must be a positive integer`);
  }
}

export function planNineSlice(width, height, corner, edge) {
  if (width <= 0 || height <= 0) return [];
  assertPositiveInt(corner, 'nine_slice.corner');
  assertPositiveInt(edge, 'nine_slice.edge');
  const c = corner;
  if (width < 2 * c || height < 2 * c) {
    return [{ piece: 'c', x: 0, y: 0, w: width, h: height }];
  }
  const innerW = width - 2 * c;
  const innerH = height - 2 * c;
  const pieces = [
    { piece: 'nw', x: 0, y: 0, w: c, h: c },
    { piece: 'ne', x: width - c, y: 0, w: c, h: c },
    { piece: 'sw', x: 0, y: height - c, w: c, h: c },
    { piece: 'se', x: width - c, y: height - c, w: c, h: c },
  ];
  const nCols = Math.max(1, Math.ceil(innerW / edge));
  const colW = innerW / nCols;
  for (let i = 0; i < nCols; i++) {
    const x = c + i * colW;
    pieces.push({ piece: 'n', x, y: 0, w: colW, h: c });
    pieces.push({ piece: 's', x, y: height - c, w: colW, h: c });
  }
  const nRows = Math.max(1, Math.ceil(innerH / edge));
  const rowH = innerH / nRows;
  for (let j = 0; j < nRows; j++) {
    const y = c + j * rowH;
    pieces.push({ piece: 'w', x: 0, y, w: c, h: rowH });
    pieces.push({ piece: 'e', x: width - c, y, w: c, h: rowH });
  }
  for (let j = 0; j < nRows; j++) {
    for (let i = 0; i < nCols; i++) {
      pieces.push({
        piece: 'c',
        x: c + i * colW,
        y: c + j * rowH,
        w: colW,
        h: rowH,
      });
    }
  }
  return pieces;
}

function assertDefsSafe(defsText) {
  const lowered = String(defsText).toLowerCase();
  if (lowered.includes('<script') || lowered.includes('foreignobject')) {
    throw new SkinPackError('Skin pack defs SVG must not include script or foreignObject');
  }
  if (EVENT_HANDLER_ATTR.test(defsText) || JS_PROTOCOL.test(defsText)) {
    throw new SkinPackError('Skin pack defs SVG must not include script or event handlers');
  }
}

function assertManifest(raw) {
  if (!raw || typeof raw !== 'object') {
    throw new SkinPackError('Skin pack manifest must be a JSON object');
  }
  try {validateResources(raw.resources||{});resolveStyles(raw);}catch(error){throw new SkinPackError(error.message);}
  if(raw.palette != null) {
    const p=raw.palette;
    if(!p || typeof p!=='object' || Object.keys(p).sort().join(',')!=='canvas,grid,series,text' || !Array.isArray(p.series) || p.series.length!==6 || ![p.canvas,p.text,p.grid,...p.series].every(c=>typeof c==='string' && HEX.test(c))) throw new SkinPackError('Invalid chart palette');
  }
  if (raw.schema !== SCHEMA) {
    throw new SkinPackError(`Skin pack schema must be "${SCHEMA}"`);
  }
  if (typeof raw.id !== 'string' || !raw.id.trim()) {
    throw new SkinPackError('Skin pack id must be a nonempty string');
  }
  if (!Number.isInteger(raw.version) || raw.version < 1) {
    throw new SkinPackError('Skin pack version must be a positive integer');
  }
  if (typeof raw.baker !== 'string' || !raw.baker.trim()) {
    throw new SkinPackError('Skin pack baker must be a nonempty string');
  }
  if (!raw.tokens || typeof raw.tokens !== 'object') {
    throw new SkinPackError('Skin pack tokens must be an object');
  }
  for (const key of REQUIRED_TOKENS) {
    if (!HEX.test(raw.tokens[key] || '')) {
      throw new SkinPackError(`Skin pack token ${key} must be a six-digit hex colour`);
    }
  }
  if (typeof raw.defs_href !== 'string' || !raw.defs_href) {
    throw new SkinPackError('Skin pack defs_href must be a nonempty string');
  }
  if (!/^[A-Za-z0-9._-]+(?:\/[A-Za-z0-9._-]+)*$/.test(raw.defs_href) || raw.defs_href.split('/').includes('..')) {
    throw new SkinPackError('Skin pack defs_href must be pack-relative without traversal');
  }
  if (!raw.families || typeof raw.families !== 'object' || !Object.keys(raw.families).length) {
    throw new SkinPackError('Skin pack families must be a nonempty object');
  }
  if (raw.profile != null && (typeof raw.profile !== 'string' || !raw.profile.trim())) {
    throw new SkinPackError('Skin pack profile must be a nonempty string when present');
  }
  const profile = typeof raw.profile === 'string' ? raw.profile.trim() : null;
  for (const family of Object.values(raw.families)) {
    for (const entry of Object.values(family)) {
      if (!FIT_MODES.has(entry.fit)) {
        throw new SkinPackError(`Unknown symbol fit: ${entry.fit}`);
      }
      if (typeof entry.symbol !== 'string' || !entry.symbol) {
        throw new SkinPackError('Symbol entries require a symbol id');
      }
      if (entry.fit === 'nine_slice') {
        if (!entry.nine_slice || typeof entry.nine_slice !== 'object') {
          throw new SkinPackError('nine_slice metadata is required when fit is nine_slice');
        }
        assertPositiveInt(entry.nine_slice.corner, 'nine_slice.corner');
        assertPositiveInt(entry.nine_slice.edge, 'nine_slice.edge');
        if (entry.content_inset) {
          const ih = entry.intrinsic?.height;
          if (!Number.isInteger(ih) || ih < 1) {
            throw new SkinPackError('nine_slice with content_inset requires intrinsic height');
          }
        }
      }
      if (entry.fit === 'tile') {
        const width = entry.intrinsic?.width;
        const height = entry.intrinsic?.height;
        if (!Number.isInteger(width) || !Number.isInteger(height) || width < 1 || height < 1) {
          throw new SkinPackError('tile fit requires intrinsic width/height');
        }
      }
    }
  }
  assertProfileAndFamilies(profile, raw.families, raw.states);
  if (profile != null) {
    raw.profile = profile;
  }
  return raw;
}

function requireSymbols(familyName, family, required, label) {
  if (!family || typeof family !== 'object') {
    throw new SkinPackError(`${label} requires families.${familyName}`);
  }
  for (const name of required) {
    if (!(name in family)) {
      throw new SkinPackError(`${label} requires families.${familyName}.${name}`);
    }
  }
}

function assertProfileAndFamilies(profile, families, states) {
  if (families.flowchart) {
    requireSymbols('flowchart', families.flowchart, FLOWCHART_SYMBOLS, 'flowchart family');
  }
  if (families.glyph) {
    requireSymbols('glyph', families.glyph, GLYPH_SYMBOLS, 'glyph family');
  }
  if (profile === 'desktop-instruments-v1') {
    requireSymbols('chrome', families.chrome, ["window", "button", "launcher", "title_close", "title_minimize", "title_maximize", "title_restore", "resize_grip", "desktop", "taskbar", "dock", "menu_bar", "menu_item", "menu_separator", "tooltip", "dialog", "panel", "group", "toolbar", "statusbar", "tab", "tab_panel", "list", "list_item", "tree_expander", "table_header", "table_cell", "selection", "focus_ring", "text_field", "text_area", "caret", "pointer", "scrollbar_track", "scrollbar_thumb", "scrollbar_arrow", "splitter", "checkbox", "radio", "toggle", "progress"], profile);
    requireSymbols('instrument', families.instrument, ["numeric_field", "stepper", "knob", "dial_pointer", "slider_track", "slider_thumb", "dropdown", "segmented_choice", "detent", "trigger_pad", "readout", "segment", "meter_track", "meter_fill", "meter_peak", "gauge", "gauge_pointer", "lamp", "socket", "plug", "image_frame", "legend_swatch", "plot_frame", "annotation"], profile);
    for(const family of ['chrome','instrument']) for(const name of ["normal", "hover", "pressed", "focused", "disabled", "selected", "checked", "unavailable", "active", "inactive", "connected", "disconnected"]) if(!states?.[family]?.[name]) throw new SkinPackError('Missing state '+family+'.'+name);
  }
  if (profile === PROFILE_BISCUITBOX_DESKTOP_V1) {
    requireSymbols('chrome', families.chrome, BISCUITBOX_MIN_SYMBOLS, profile);
    return;
  }
  if (profile === PROFILE_JUNE_BUBBLE_TROUBLE) {
    requireSymbols('chrome', families.chrome, CHROME_BASIC_SYMBOLS, profile);
    requireSymbols('glyph', families.glyph, GLYPH_SYMBOLS, profile);
    if (!states || typeof states !== 'object' || !states.frontier || typeof states.frontier !== 'object') {
      throw new SkinPackError(`${profile} requires states.frontier`);
    }
    for (const name of FRONTIER_STATES) {
      if (!(name in states.frontier)) {
        throw new SkinPackError(`${profile} requires states.frontier.${name}`);
      }
    }
    return;
  }
  if (profile === PROFILE_CHROME_BASIC || families.chrome) {
    requireSymbols('chrome', families.chrome, CHROME_BASIC_SYMBOLS, profile || 'chrome family');
  }
}

async function readDirectoryPack(baseUrl, fetcher=globalThis.fetch) {
  const base = baseUrl.endsWith('/') ? baseUrl : `${baseUrl}/`;
  const manifestRes = await fetcher(`${base}manifest.json`);
  if (!manifestRes.ok) {
    throw new SkinPackError(`Failed to fetch manifest.json (${manifestRes.status})`);
  }
  const manifest = assertManifest(await manifestRes.json());
  const defsRes = await fetcher(`${base}${manifest.defs_href}`);
  if (!defsRes.ok) {
    throw new SkinPackError(`Failed to fetch ${manifest.defs_href} (${defsRes.status})`);
  }
  const defsText = await defsRes.text();
  validateArtwork(manifest, defsText);
  const resources=await loadMaterials(manifest,async href=>{const r=await fetcher(base+href);if(!r.ok)throw new SkinPackError('Cannot fetch image resource');return new Uint8Array(await r.arrayBuffer());});
  return { manifest, defsText, baseUrl: base, resources };
}

/**
 * Load a pack from an HTTP(S) directory URL.
 * ZIP/File loading requires a host-provided unzip helper in a later slice;
 * pass { unzip: async (blob) => ({ 'manifest.json': text, ... }) } when ready.
 */
export async function loadPack(source, options = {}) {
  if (typeof source === 'string') {
    if(/^(?:builtin:)?[A-Za-z][A-Za-z0-9_-]*$/.test(source)) return new SkinRegistry(options).load(source);
    return readDirectoryPack(source, options.fetch);
  }
  if (typeof Blob !== 'undefined' && source instanceof Blob) {
    if (!options.unzip) {
      throw new SkinPackError(
        'ZIP/File packs require options.unzip; directory URLs work without it in this MVP',
      );
    }
    const files = await options.unzip(source);
    if (!files['manifest.json']) {
      throw new SkinPackError('Archive must contain manifest.json at root');
    }
    const manifest = assertManifest(JSON.parse(files['manifest.json']));
    const defsText = files[manifest.defs_href];
    if (typeof defsText !== 'string') {
      throw new SkinPackError(`Archive missing ${manifest.defs_href}`);
    }
    validateArtwork(manifest, defsText);
    const resources=await loadMaterials(manifest,async href=>{if(!(files[href] instanceof Uint8Array))throw new SkinPackError('Archive images require Uint8Array bytes');return files[href];});
    return { manifest, defsText, baseUrl: null, files, resources };
  }
  throw new SkinPackError('loadPack expects a directory URL string or Blob/File');
}

const NS = 'http://www.w3.org/2000/svg';

function el(name, attrs = {}) {
  const node = document.createElementNS(NS, name);
  for (const [k, v] of Object.entries(attrs)) {
    if (v == null) continue;
    node.setAttribute(k, String(v));
  }
  return node;
}

const COMMON = ['id', 'fill', 'stroke', 'stroke-width', 'opacity', 'transform', 'vector-effect'];
const ATTRS = {
  svg: ['width', 'height', 'viewBox', 'aria-hidden', 'data-ink', 'xmlns'],
  defs: [], symbol: ['viewBox', 'preserveAspectRatio'], g: [],
  rect: ['x', 'y', 'width', 'height', 'rx', 'ry'], circle: ['cx', 'cy', 'r'],
  ellipse: ['cx', 'cy', 'rx', 'ry'], path: ['d'], line: ['x1','y1','x2','y2'],
  polyline: ['points'], polygon: ['points'], use: ['href','x','y','width','height'],
};

function validatePath(raw) {
  const tokenPattern=/[MmLlHhVvCcSsQqTtAaZz]|[+-]?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?/g;
  const tokens=raw.match(tokenPattern)||[];
  if(raw.replace(tokenPattern,'').replace(/[\s,]/g,'') || !/^[Mm]$/.test(tokens[0]||'')) throw new SkinPackError('Invalid path data');
  const arity={M:2,L:2,H:1,V:1,C:6,S:4,Q:4,T:2,A:7,Z:0};
  let command=null,i=0;
  while(i<tokens.length) {
    if(/^[a-z]$/i.test(tokens[i])) command=tokens[i++].toUpperCase();
    if(command===null) throw new SkinPackError('Missing path command');
    const count=arity[command];
    if(count===0) {command=null;continue;}
    const values=tokens.slice(i,i+count).map(Number);
    if(values.length!==count || !values.every(Number.isFinite)) throw new SkinPackError('Invalid path arguments');
    if(command==='A' && (values[0]<0 || values[1]<0 || ![0,1].includes(values[3]) || ![0,1].includes(values[4]))) throw new SkinPackError('Invalid arc');
    i+=count;
  }
}

export function validateArtwork(manifest, defsText) {
  assertDefsSafe(defsText);
  const doc = new DOMParser().parseFromString(defsText, 'image/svg+xml');
  if (doc.querySelector('parsererror') || !doc.querySelector('svg > defs')) {
    throw new SkinPackError('Invalid SVG defs document');
  }
  const ids = new Map();
  for (const node of doc.querySelectorAll('*')) {
    const tag = node.localName;
    if (!(tag in ATTRS)) throw new SkinPackError(`Unsupported SVG element ${tag}`);
    for (const attr of [...node.attributes]) {
      const name = attr.localName || attr.name;
      if (![...COMMON, ...ATTRS[tag]].includes(name)) throw new SkinPackError(`Unsupported SVG attribute ${name}`);
      if (['fill','stroke'].includes(name) && attr.value !== 'none' && !HEX.test(attr.value)) throw new SkinPackError('Unsupported paint');
      if (name === 'vector-effect' && attr.value !== 'non-scaling-stroke') throw new SkinPackError('Unsupported vector-effect');
      if (name === 'href' && !/^#[A-Za-z0-9_-]+$/.test(attr.value)) throw new SkinPackError('Only local symbol references are supported');
      if (name === 'transform' && !/^(translate|scale)\(\s*[+-]?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?(?:[,\s]+[+-]?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?)?\s*\)$/.test(attr.value)) throw new SkinPackError('Unsupported transform');
      if(name==='transform' && !(attr.value.match(/[+-]?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?/g)||[]).map(Number).every(Number.isFinite)) throw new SkinPackError('Nonfinite transform');
      if (['x','y','width','height','rx','ry','r','cx','cy','x1','x2','y1','y2','stroke-width','opacity'].includes(name)) {
        const v=Number(attr.value);
        if (!Number.isFinite(v) || (['width','height','rx','ry','r','stroke-width'].includes(name) && v<0) || (name==='opacity' && (v<0 || v>1))) throw new SkinPackError(`Invalid ${name}`);
      }
    }
    if(tag==='path') validatePath(node.getAttribute('d')||'');
    if(tag==='polyline' || tag==='polygon') {
      const raw=(node.getAttribute('points')||'').trim();
      const points=raw?raw.split(/[\s,]+/).map(Number):[];
      if(points.length%2 || !points.every(Number.isFinite)) throw new SkinPackError('Invalid point list');
    }
    const id=node.getAttribute('id');
    if (id) { if (ids.has(id)) throw new SkinPackError(`Duplicate id ${id}`); ids.set(id,node); }
    if (tag === 'symbol') {
      const vb=(node.getAttribute('viewBox') || '').trim().split(/[\s,]+/).map(Number);
      if (vb.length!==4 || !vb.every(Number.isFinite) || vb[2]<=0 || vb[3]<=0) throw new SkinPackError('Invalid symbol viewBox');
      if (node.hasAttribute('preserveAspectRatio') && node.getAttribute('preserveAspectRatio') !== 'none') throw new SkinPackError('Only preserveAspectRatio=none supported');
      node.setAttribute('preserveAspectRatio','none');
    }
  }
  function walk(node, seen=new Set()) {
    if (node.localName==='use') {
      const id=(node.getAttribute('href') || '').slice(1), target=ids.get(id);
      if (!target || target.localName!=='symbol' || seen.has(id)) throw new SkinPackError(`Missing or recursive symbol ${id}`);
      walk(target,new Set([...seen,id]));
    }
    for(const child of node.children) walk(child,seen);
  }
  for (const family of Object.values(manifest.families)) for(const entry of Object.values(family)) {
    if(entry.state_group!==undefined&&(typeof entry.state_group!=='string'||!entry.state_group.trim()||!Object.hasOwn(manifest.states||{},entry.state_group)))throw new SkinPackError('Unknown symbol state_group');
    const required=[entry.symbol,...Object.values(entry.state_symbols || {})];
    if(entry.fit==='nine_slice') for(const piece of ['nw','ne','sw','se','n','s','e','w','c']) required.push(`${entry.nine_slice.symbol_prefix || entry.symbol}-${piece}`);
    for(const id of required) {const node=ids.get(id); if(!node || node.localName!=='symbol') throw new SkinPackError(`Missing symbol ${id}`);walk(node,new Set([id]));}
    for(const key of ['min_width','min_height']) if(entry[key]!=null) assertPositiveInt(entry[key],key);
    if(entry.content_inset && ['top','right','bottom','left'].some(k=>!Number.isInteger(entry.content_inset[k]) || entry.content_inset[k]<0)) throw new SkinPackError('Invalid content inset');
  }
  if (manifest.states) for(const group of Object.values(manifest.states)) for(const paints of Object.values(group)) {
    for(const [key,value] of Object.entries(paints)) if(!['fill','stroke'].includes(key) || !HEX.test(value)) throw new SkinPackError('Invalid state paint');
  }
  return doc;
}

let defsSequence=0;
const definitions=new WeakMap();
/** Resource-identity cache scoped to one SVG root; IDs never escape this namespace. */
export function ensureDefs(svg, pack) {
  const key=JSON.stringify(pack.manifest)+'\n'+pack.defsText;
  let cache=definitions.get(svg);
  if(!cache) {cache=new Map();definitions.set(svg,cache);}
  if(cache.has(key) && cache.get(key).node.parentNode===svg) return cache.get(key);
  const parsed=validateArtwork(pack.manifest,pack.defsText);
  const prefix=`skin-pack-${++defsSequence}-`;
  const dest=el('defs',{id:prefix+'defs'}), ids=new Map();
  for(const node of parsed.querySelectorAll('[id]')) ids.set(node.getAttribute('id'),prefix+node.getAttribute('id'));
  for(const node of parsed.querySelectorAll('*')) {
    if(node.hasAttribute('id')) node.setAttribute('id',ids.get(node.getAttribute('id')));
    if(node.hasAttribute('href')) node.setAttribute('href','#'+ids.get(node.getAttribute('href').slice(1)));
  }
  for(const child of [...parsed.querySelector('defs').childNodes]) dest.appendChild(document.importNode(child,true));
  svg.insertBefore(dest,svg.firstChild);
  const result={node:dest,ids,release(){cache.delete(key);dest.remove();}};cache.set(key,result);return result;
}

/**
 * Create a namespaced group for a symbol instance.
 * Returns { element, resize, setState, dispose }.
 */
let _titleClipSeq = 0;

export function createInstance(svg, pack, family, name, { width = 100, height = 40, state = 'normal' } = {}) {
  if(!pack.manifest.families?.[family]?.[name]) throw new SkinPackError(`Unknown symbol ${family}.${name}`);
  const instancePack={...pack,manifest:{...pack.manifest,id:pack.manifest.id+'-instance-'+(++defsSequence)}};
  const defs = ensureDefs(svg, instancePack);
  const entry = pack.manifest.families?.[family]?.[name];
  // Keep all variants and their transitive references, not an entire pack per
  // widget. State paints remain isolated while dense desktops stay responsive.
  const symbols=new Map([...defs.node.querySelectorAll('symbol')].map(n=>[n.id,n])),needed=new Set();
  function retain(id){if(needed.has(id))return;needed.add(id);const node=symbols.get(id);if(node)for(const use of node.querySelectorAll('use'))retain(use.getAttribute('href').slice(1));}
  for(const id of [entry.symbol,...Object.values(entry.state_symbols||{})])retain(defs.ids.get(id));
  if(entry.fit==='nine_slice')for(const piece of ['nw','n','ne','w','c','e','sw','s','se'])retain(defs.ids.get(`${entry.nine_slice.symbol_prefix||entry.symbol}-${piece}`));
  for(const [id,node]of symbols)if(!needed.has(id))node.remove();
  const originalDefs=defs.node.cloneNode(true);
  if (!entry) {
    throw new SkinPackError(`Unknown symbol ${family}.${name}`);
  }
  const g = el('g', {
    class: `skin-pack-instance family-${family} symbol-${name}`,
    'data-state': state,
  });
  svg.appendChild(g);
  const titleClipId = `skin-title-clip-${family}-${name}-${++_titleClipSeq}`;
  let titleClipPath = null;
  let titleClipDefs = null;

  function ensureTitleClip(w, clipH) {
    if (!titleClipPath) {
      titleClipDefs=el('defs');svg.insertBefore(titleClipDefs,svg.firstChild);
      titleClipPath = el('clipPath', { id: titleClipId, clipPathUnits: 'userSpaceOnUse' });
      titleClipPath.appendChild(el('rect', { x: 0, y: 0, width: w, height: clipH }));
      titleClipDefs.appendChild(titleClipPath);
    } else {
      const rect = titleClipPath.querySelector('rect');
      if (rect) {
        rect.setAttribute('width', String(w));
        rect.setAttribute('height', String(clipH));
      }
    }
    return titleClipId;
  }

  function paint(w, h) {
    if (![w,h].every(Number.isFinite) || w < (entry.min_width || 1) || h < (entry.min_height || 1)) throw new SkinPackError('Instance size below manifest minimum');
    if (entry.fit === 'none') { w=entry.intrinsic?.width || w; h=entry.intrinsic?.height || h; }
    while (g.firstChild) g.removeChild(g.firstChild);
    if (entry.fit === 'nine_slice' && entry.nine_slice) {
      const { corner, edge, symbol_prefix: prefix = entry.symbol } = entry.nine_slice;
      for (const piece of planNineSlice(w, h, corner, edge)) {
        const use = el('use', {
          href: `#${defs.ids.get(`${prefix}-${piece.piece}`)}`,
          x: piece.x,
          y: piece.y,
          width: piece.w,
          height: piece.h,
        });
        g.appendChild(use);
      }
      // Overlay main symbol clipped to content_inset.top (fixed layout band).
      const inset = entry.content_inset;
      if (inset) {
        const intrinsicH = entry.intrinsic?.height;
        if (!Number.isInteger(intrinsicH) || intrinsicH < 1) {
          throw new SkinPackError(
            `Symbol ${family}.${name} nine_slice with content_inset requires intrinsic height`,
          );
        }
        const clipH = Math.max(inset.top, 1);
        const titleVb = Math.max(inset.top - inset.bottom, corner, 1);
        const placedH = (clipH * intrinsicH) / titleVb;
        const clipId = ensureTitleClip(w, clipH);
        const title = el('g', { 'clip-path': `url(#${clipId})` });
        title.appendChild(
          el('use', {
            href: `#${defs.ids.get(entry.symbol)}`,
            x: 0,
            y: 0,
            width: w,
            height: placedH,
          }),
        );
        g.appendChild(title);
      }
      return;
    }
    if (entry.fit === 'tile') {
      const tileW = entry.intrinsic?.width;
      const tileH = entry.intrinsic?.height;
      if (!Number.isInteger(tileW) || !Number.isInteger(tileH) || tileW < 1 || tileH < 1) {
        throw new SkinPackError(`Symbol ${family}.${name} fit tile requires intrinsic width/height`);
      }
      if(Math.ceil(w/tileW)*Math.ceil(h/tileH)>10000) throw new SkinPackError('Too many tiles');
      const viewport=el('svg',{x:0,y:0,width:w,height:h,overflow:'hidden'});g.appendChild(viewport);
      let row = 0;
      for (let y = 0; y < h; y += tileH, row++) {
        let col = 0;
        const sliceH = Math.min(tileH, h - y);
        for (let x = 0; x < w; x += tileW, col++) {
          const sliceW = Math.min(tileW, w - x);
          viewport.appendChild(
            el('use', {
              href: `#${defs.ids.get(entry.symbol)}`,
              x,
              y,
              width: tileW,
              height: tileH,
            }),
          );
        }
      }
      return;
    }
    g.appendChild(
      el('use', {
        href: `#${defs.ids.get(entry.symbol)}`,
        x: 0,
        y: 0,
        width: w,
        height: h,
      }),
    );
  }

  try { paint(width, height); } catch(error) {g.remove();defs.release();titleClipDefs?.remove();throw error;}

  const instance = {
    element: g,
    resize(w, h) {
      paint(w, h);
      instance.setState(g.getAttribute("data-state"));
    },
    setState(next) {
      const paints = next === 'normal' ? null : pack.manifest.states?.[entry.state_group || family]?.[next];
      if (!paints && next !== 'normal') throw new SkinPackError(`Unknown state ${next}`);
      g.setAttribute('data-state', next);
      const selected=(entry.state_symbols || {})[next] || entry.symbol;
      for(const use of g.querySelectorAll('use')) if([...Object.values(entry.state_symbols || {}),entry.symbol].some(id=>use.getAttribute('href')==='#'+defs.ids.get(id))) use.setAttribute('href','#'+defs.ids.get(selected));
      defs.node.replaceChildren(...[...originalDefs.childNodes].map(n=>n.cloneNode(true)));
      for (const symbol of defs.node.querySelectorAll('symbol')) {
        if (paints) for(const shape of symbol.querySelectorAll('rect,circle,ellipse,path,line,polyline,polygon')) for(const [key,value] of Object.entries(paints)) if(shape.hasAttribute(key) && shape.getAttribute(key)!=='none') shape.setAttribute(key,value);
      }
    },
    dispose() {
      g.remove();
      defs.release();
      if (titleClipPath) {
        titleClipDefs.remove();
        titleClipDefs=null;
        titleClipPath = null;
      }
    },
  };
  try {instance.setState(state);} catch(error) {instance.dispose();throw error;}
  return instance;
}

export const svgSkinPack = {
  SCHEMA,
  SkinPackError,
  loadPack,
  ensureDefs,
  createInstance,
  planNineSlice,
};

import { SkinRegistry } from './registry.js';
export { SkinRegistry };

export {loadPortableFonts, portableSans, portableMono, portableSerif} from './fonts.js';

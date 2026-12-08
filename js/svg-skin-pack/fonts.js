/** Explicit portable faces: await before measuring or displaying text. */
export const portableSans = '"Unchartable Inter", "Unchartable Symbols"';
export const portableSerif = '"Unchartable Serif", "Unchartable Inter", "Unchartable Symbols"';
export const portableMono = '"Unchartable Mono", "Unchartable Inter", "Unchartable Symbols"';
export async function loadPortableFonts(base = new URL('../fonts/', import.meta.url)) {
  if (typeof FontFace === 'undefined' || !globalThis.document?.fonts) throw new Error('FontFace and document.fonts are required');
  const specs = [
    ['Unchartable Inter','Inter-Regular.ttf','normal','100 900'],
    ['Unchartable Inter','Inter-Italic.ttf','italic','100 900'],
    ['Unchartable Mono','RobotoMono-Regular.ttf','normal','100 900'],
    ['Unchartable Mono','RobotoMono-Italic.ttf','italic','100 900'],
    ['Unchartable Serif','NotoSerif-Regular.ttf','normal','400'],
    ['Unchartable Serif','NotoSerif-Bold.ttf','normal','700'],
    ['Unchartable Serif','NotoSerif-Italic.ttf','italic','400'],
    ['Unchartable Serif','NotoSerif-BoldItalic.ttf','italic','700'],
    ['Unchartable Symbols','NotoSansSymbols2-Regular.ttf','normal','400'],
  ];
  const faces = await Promise.all(specs.map(async ([family,file,style,weight]) => {
    const face = new FontFace(family, `url("${new URL(file,base).href}")`, {style,weight});
    return await face.load();
  }));
  faces.forEach(face => document.fonts.add(face));
  return {sans:portableSans,mono:portableMono,serif:portableSerif,dispose:()=>faces.forEach(face=>document.fonts.delete(face))};
}

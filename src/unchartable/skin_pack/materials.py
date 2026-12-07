"""Bounded packaged PNG materials; no external URLs or SVG image execution."""
from dataclasses import dataclass
import math
import struct
from pathlib import PurePosixPath
from .model import SkinPackError


def validate_resources(resources):
    if not isinstance(resources,dict) or len(resources)>64:raise SkinPackError('resources must contain at most 64 images')
    for name,s in resources.items():
        if not isinstance(name,str) or not name or not isinstance(s,dict) or set(s)!={'href','type','width','height'}:raise SkinPackError('Invalid image resource declaration')
        href=s['href']
        if not isinstance(href,str) or not href.endswith('.png') or any(c in href for c in ('\\',':','%','?','#')) or href.startswith('/') or '..' in PurePosixPath(href).parts:raise SkinPackError('Invalid PNG resource path')
        if s['type']!='image/png' or any(type(s[k]) is not int or not 1<=s[k]<=4096 for k in ('width','height')) or s['width']*s['height']>4194304:raise SkinPackError('Invalid PNG resource dimensions/type')


def validate_resource_bytes(spec,data):
    from ..scene_service import validate_png,SceneLimits
    try:
        validate_png(data,SceneLimits(max_pixels=4194304,max_image_bytes=2097152))
        w,h,depth,colour=struct.unpack('>IIBB',data[16:26])
        if (w,h)!=(spec['width'],spec['height']) or depth!=8 or colour not in (2,6):raise ValueError('Resources require 8-bit RGB/RGBA PNG matching declared dimensions')
    except (ValueError,struct.error) as exc:raise SkinPackError(str(exc)) from exc


@dataclass(frozen=True)
class PackImage:
    """Render a named validated PNG using stretch/contain/cover/tile fit.

    Authored alpha is retained. Fit affects geometry only; no pixel resampling
    or colour transforms happen during pack loading. Resources remain self-contained.
    """
    name: str
    fit: str='contain'

    def arrange(self,context,width,height):
        from ..scene import Image,Group
        if not all(math.isfinite(v) and v>0 for v in (width,height)) or self.fit not in ('stretch','contain','cover','tile'):raise ValueError('Invalid image fit/bounds')
        pack=context.skin_pack
        try:spec=pack.manifest.resources[self.name]
        except (KeyError,TypeError) as exc:raise SkinPackError('Missing required image resource') from exc
        data=(pack.root/spec['href']).read_bytes();validate_resource_bytes(spec,data)
        iw,ih=spec['width'],spec['height']
        if self.fit=='tile':
            if math.ceil(width/iw)*math.ceil(height/ih)>10000:raise ValueError('Too many image tiles')
            items=tuple(Image(x*iw,y*ih,iw,ih,data) for y in range(math.ceil(height/ih)) for x in range(math.ceil(width/iw)))
        else:
            scale=(max if self.fit=='cover' else min)(width/iw,height/ih)
            w,h=(width,height) if self.fit=='stretch' else (iw*scale,ih*scale)
            items=(Image((width-w)/2,(height-h)/2,w,h,data),)
        return (Group(items,clip=(0,0,width,height)),)

"""Ordered, host-configured discovery of bundled and independently owned skins."""
from __future__ import annotations
from dataclasses import dataclass
from importlib import resources
import json
from pathlib import Path, PurePosixPath
import tempfile
from urllib.parse import urlsplit, urljoin
from urllib.request import urlopen, url2pathname
from .model import SkinPackError
from .load import load_skin_pack

CATALOG_SCHEMA = 'svg-skin-catalog/v1'
MAX_DOWNLOAD = 8 * 1024 * 1024


def _relative(value):
    if not isinstance(value, str) or not value or '\\' in value or '%' in value:
        raise SkinPackError('Catalogue paths must be plain relative paths')
    parts = urlsplit(value)
    if parts.scheme or parts.netloc or parts.query or parts.fragment or value.startswith('/') or '..' in PurePosixPath(value).parts:
        raise SkinPackError('Catalogue path escapes its source')
    return value


def _read_url(url, timeout):
    try:
        with urlopen(url, timeout=timeout) as response:
            if urlsplit(response.geturl()).scheme not in ('http', 'https'):
                raise SkinPackError('Unsupported download redirect')
            data = response.read(MAX_DOWNLOAD + 1)
        if len(data) > MAX_DOWNLOAD:
            raise SkinPackError('Skin resource exceeds download limit')
        return data
    except (OSError, ValueError) as exc:
        raise SkinPackError(f'Cannot fetch skin resource {url}: {exc}') from exc


def _json(data):
    try:
        return json.loads(data)
    except (ValueError, UnicodeError) as exc:
        raise SkinPackError('Skin catalogue/resource is not valid JSON') from exc


@dataclass(frozen=True)
class SkinSource:
    """A discoverable skin ID with explicit location and source provenance.

    Discovery reads catalogues; loading performs full artwork validation.
    ``source`` identifies the configured search root or the bundled library.

    >>> SkinSource('example', '/skins/example', 'local').id
    'example'
    """
    id: str
    location: str
    source: str
    profile: str | None = None


class SkinRegistry:
    """Discover and load skin IDs from an ordered host-owned search path.

    Additional sources win in listed order, then bundled skins. ``builtin:ID``
    explicitly selects bundled artwork even if an external ID shadows it.
    Local paths/file URLs accept a pack, ZIP or parent directory; HTTP(S) roots
    expose skins.json. No URLs are fetched until discover() or load() is called.
    Invalid configured sources fail explicitly rather than silently falling back.

    >>> registry = SkinRegistry()
    >>> registry.load('studio-digital').manifest.id
    'studio-digital'
    >>> 'skittles' in {skin.id for skin in registry.discover()}
    True
    """
    def __init__(self, search_urls=(), *, include_bundled=True, timeout=10):
        if isinstance(search_urls, (str, Path)):
            raise ValueError('search_urls must be a sequence of sources')
        if timeout <= 0:
            raise ValueError('timeout must be positive')
        self.search_urls = tuple(str(value) for value in search_urls)
        self.include_bundled = include_bundled
        self.timeout = timeout

    @staticmethod
    def bundled_root():
        return Path(str(resources.files('unchartable').joinpath('data', 'skins')))

    def _catalog(self, source, *, bundled=False):
        parts = urlsplit(source)
        if parts.scheme in ('http', 'https'):
            url = source if source.endswith('.json') else source.rstrip('/') + '/skins.json'
            raw = _json(_read_url(url, self.timeout))
            base = urljoin(url, './')
            return self._entries(raw, source, lambda href: urljoin(base, href))
        if parts.scheme == 'file':
            if parts.netloc not in ('', 'localhost') or parts.query or parts.fragment:
                raise SkinPackError('file URLs must identify a local path')
            root = Path(url2pathname(parts.path))
        elif parts.scheme and not (len(parts.scheme) == 1 and len(source) > 2 and source[1] == ':'):
            raise SkinPackError(f'Unsupported skin source scheme: {parts.scheme}')
        else:
            root = Path(source).expanduser()
        root = root.resolve()
        def relative(href):
            result = (root / href).resolve()
            if not result.is_relative_to(root):
                raise SkinPackError('Catalogue path escapes its directory')
            return str(result)
        if root.is_file() and root.suffix.lower() in ('.zip', '.skinpack'):
            pack = load_skin_pack(root)
            return [SkinSource(pack.manifest.id, str(root), source, pack.manifest.profile)]
        if root.is_file() and root.suffix == '.json':
            data = _json(root.read_bytes());root = root.parent
            return self._entries(data, source, relative)
        if not root.is_dir():
            raise SkinPackError(f'Skin search directory does not exist: {root}')
        if (root / 'skins.json').is_file():
            return self._entries(_json((root / 'skins.json').read_bytes()), 'bundled' if bundled else source, relative)
        candidates = [root] if (root / 'manifest.json').is_file() else sorted(p for p in root.iterdir() if (p.is_dir() and (p / 'manifest.json').is_file()) or (p.is_file() and p.suffix.lower() in ('.zip', '.skinpack')))
        result = []
        for candidate in candidates:
            if not candidate.resolve().is_relative_to(root):
                raise SkinPackError('Discovered pack escapes source directory')
            pack = load_skin_pack(candidate)
            result.append(SkinSource(pack.manifest.id, str(candidate), source, pack.manifest.profile))
        if len({item.id for item in result}) != len(result):
            raise SkinPackError('Duplicate skin IDs within one source')
        return result

    @staticmethod
    def _entries(raw, source, resolve):
        if not isinstance(raw, dict) or raw.get('schema') != CATALOG_SCHEMA or not isinstance(raw.get('skins'), list):
            raise SkinPackError('Invalid skin catalogue schema')
        result=[]; seen=set()
        for entry in raw['skins']:
            if not isinstance(entry, dict) or not isinstance(entry.get('id'), str) or not entry['id'] or entry['id'] in seen:
                raise SkinPackError('Invalid or duplicate catalogue ID')
            seen.add(entry['id'])
            result.append(SkinSource(entry['id'], resolve(_relative(entry.get('href'))), source, entry.get('profile')))
        return result

    def discover(self):
        """Return first-match sources, in search-path then bundled order."""
        found={}
        for source in self.search_urls:
            for entry in self._catalog(source):found.setdefault(entry.id, entry)
        if self.include_bundled:
            for entry in self._catalog(str(self.bundled_root()), bundled=True):found.setdefault(entry.id, entry)
        return tuple(found.values())

    def load(self, skin_id):
        """Resolve an ID and validate its artwork; never fall back after a failure."""
        if skin_id.startswith('builtin:'):
            if not self.include_bundled:raise SkinPackError('Bundled skins disabled')
            from .builtin import load_packaged_skin_pack
            return load_packaged_skin_pack(skin_id[len('builtin:'):])
        sources = self.discover()
        entry = next((item for item in sources if item.id == skin_id), None)
        if entry is None:
            raise SkinPackError(f'Unknown skin ID: {skin_id!r}')
        if urlsplit(entry.location).scheme in ('http', 'https'):
            pack = self._download(entry.location)
        else:
            pack = load_skin_pack(entry.location)
        if pack.manifest.id != skin_id:
            raise SkinPackError('Catalogue ID differs from downloaded manifest')
        return pack

    def _download(self, location):
        # Paths outlive the registry, as do directory roots from ZIP loading.
        root = Path(tempfile.mkdtemp(prefix='unchartable-download-'))
        if urlsplit(location).path.lower().endswith(('.zip', '.skinpack')):
            archive = root / 'skin.zip';archive.write_bytes(_read_url(location, self.timeout))
            return load_skin_pack(archive)
        base = location.rstrip('/') + '/'
        data = _read_url(urljoin(base, 'manifest.json'), self.timeout)
        from .validate import _parse_manifest
        manifest = _parse_manifest(_json(data))
        href = _relative(manifest.defs_href)
        (root / 'manifest.json').write_bytes(data)
        defs = root / href;defs.parent.mkdir(parents=True, exist_ok=True)
        defs.write_bytes(_read_url(urljoin(base, href), self.timeout))
        for spec in (manifest.resources or {}).values():
            href=_relative(spec['href']);resource=root/href;resource.parent.mkdir(parents=True,exist_ok=True)
            resource.write_bytes(_read_url(urljoin(base,href),self.timeout))
        return load_skin_pack(root)

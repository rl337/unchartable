"""Bundled and host-owned skin discovery, including real local HTTP serving."""
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
import json
from pathlib import Path
import tempfile
from threading import Thread
import unittest
from unchartable import SkinRegistry, SkinPackError, load_skin_pack, export_skin_pack, export_skin_library, skin_pack_palette
from unchartable.widget_skin import NAMED_PALETTES

class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self,*args):pass

class RegistryTests(unittest.TestCase):
    def test_registry_source_provider_is_injected(self):
        from pyiv import get_injector
        from unchartable import ChartConfig
        registry = SkinRegistry(include_bundled=False)
        class Config(ChartConfig):
            def get_skin_registry(self):return registry
        self.assertIs(get_injector(Config).inject(SkinRegistry), registry)

    def test_bundled_palette_and_os_catalogues(self):
        registry=SkinRegistry();ids={s.id for s in registry.discover()}
        self.assertTrue(set(NAMED_PALETTES)<=ids)
        self.assertTrue({'neostudio-macos','neostudio-linux','neostudio-vscode','neostudio-lm-studio'}<=ids)
        for name in ids:
            self.assertEqual(registry.load(name).manifest.id,name)
        for name,values in NAMED_PALETTES.items():
            skin=skin_pack_palette(load_skin_pack(name)).chart_skin()
            self.assertEqual((skin.background,skin.text,skin.grid,skin.colors),values)

    def test_path_file_url_override_and_explicit_builtin(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);pack=export_skin_pack(load_skin_pack('studio-digital'),root/'private')
            p=pack/'manifest.json';data=json.loads(p.read_text());data['tokens']['accent']='#123456';p.write_text(json.dumps(data))
            for source in (root,root.as_uri(),pack):
                registry=SkinRegistry([source]);self.assertEqual(registry.load('studio-digital').manifest.tokens['accent'],'#123456')
                self.assertNotEqual(registry.load('builtin:studio-digital').manifest.tokens['accent'],'#123456')
            self.assertEqual(load_skin_pack(pack.as_uri()).manifest.id,'studio-digital')
            self.assertEqual(load_skin_pack('studio-digital',search_urls=[root]).manifest.tokens['accent'],'#123456')
            with self.assertRaises(SkinPackError):SkinRegistry([root/'absent']).discover()

    def test_http_directory_and_archive_and_invalid_catalogue(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);export_skin_pack(load_skin_pack('skittles'),root/'pack');export_skin_pack(load_skin_pack('dusk'),root/'dusk.zip')
            catalog=root/'skins.json';catalog.write_text(json.dumps(dict(schema='svg-skin-catalog/v1',skins=[dict(id='skittles',href='pack/'),dict(id='dusk',href='dusk.zip')])))
            server=ThreadingHTTPServer(('127.0.0.1',0),partial(QuietHandler,directory=tmp));thread=Thread(target=server.serve_forever,daemon=True);thread.start()
            try:
                registry=SkinRegistry([f'http://127.0.0.1:{server.server_port}/'],include_bundled=False)
                self.assertEqual(registry.load('skittles').manifest.id,'skittles');self.assertEqual(registry.load('dusk').manifest.id,'dusk')
                catalog.write_text(json.dumps(dict(schema='svg-skin-catalog/v1',skins=[dict(id='wrong',href='pack/')])));
                with self.assertRaisesRegex(SkinPackError,'differs'):registry.load('wrong')
                for href in ('../pack/','https://elsewhere/','%2e%2e/pack/'):
                    catalog.write_text(json.dumps(dict(schema='svg-skin-catalog/v1',skins=[dict(id='wrong',href=href)])))
                    with self.assertRaises(SkinPackError):registry.discover()
            finally:server.shutdown();server.server_close();thread.join()

    def test_portable_export_includes_runtime_and_all_resources(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=export_skin_library(Path(tmp)/'library')
            self.assertTrue((root/'js/registry.js').is_file())
            self.assertEqual({s.id for s in SkinRegistry([root/'skins'],include_bundled=False).discover()},{s.id for s in SkinRegistry().discover()})

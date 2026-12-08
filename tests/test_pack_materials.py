"""Packaged PNG resource fidelity, identity and bounded decoding."""
import json
from pathlib import Path
import tempfile
from io import BytesIO
import shutil
import subprocess
import unittest
from PIL import Image
from unchartable import load_skin_pack,export_skin_pack,Figure,render,ChartConfig,PillowChartConfig,SkinPackError
from unchartable.skin_pack.materials import PackImage
from unchartable.skin_pack.instantiate import pack_resource_identity

class MaterialTests(unittest.TestCase):
    def test_images_survive_directory_archive_render_and_mutation(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=export_skin_pack(load_skin_pack('studio-digital'),Path(tmp)/'custom')
            path=root/'wood.png'
            Image.new('RGBA',(8,4),(90,45,20,128)).save(path)
            m=root/'manifest.json';raw=json.loads(m.read_text());raw['id']='custom-wood';raw['resources']={'wood':dict(href='wood.png',type='image/png',width=8,height=4)};m.write_text(json.dumps(raw))
            pack=load_skin_pack(root);identity=pack_resource_identity(pack)
            archive=export_skin_pack(pack,Path(tmp)/'custom.zip');restored=load_skin_pack(archive)
            self.assertEqual(path.read_bytes(),(restored.root/'wood.png').read_bytes())
            for base in (ChartConfig,PillowChartConfig):
                class Config(base):
                    def get_skin_pack(self):return restored
                for fit in ('stretch','contain','cover','tile'):
                    result=render(Figure(PackImage('wood',fit),64,64,padding=0),config=Config)
                    self.assertGreater(len(result.data),100)
            Image.new('RGBA',(8,4),(0,120,20,128)).save(path)
            self.assertNotEqual(identity,pack_resource_identity(load_skin_pack(root)))
            node=shutil.which('node')
            if node:
                module=(Path(__file__).parents[1]/'js/svg-skin-pack/materials.js').as_uri()
                js="import {validatePng} from "+json.dumps(module)+";import fs from 'node:fs';let b=fs.readFileSync(process.argv[1]);await validatePng({width:8,height:4},b);b[40]^=1;await validatePng({width:8,height:4},b).then(()=>{throw Error('accepted corrupt PNG')},()=>{});"
                subprocess.run([node,'--input-type=module','-e',js,str(path)],check=True)
            path.write_bytes(path.read_bytes()[:-3])
            with self.assertRaises(SkinPackError):load_skin_pack(root)

"""Release provenance must reject mismatched tags and modified artifacts."""
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('release_manifest', ROOT / 'scripts/release_manifest.py')
release = importlib.util.module_from_spec(spec)
spec.loader.exec_module(release)


class ReleaseTests(unittest.TestCase):
    def test_tag_version_agreement(self):
        release.validate_tag('refs/tags/v0.1.0', '0.1.0')
        for ref in ('refs/heads/master', 'refs/tags/v0.2.0', 'v0.1.0', ''):
            with self.subTest(ref=ref), self.assertRaises(ValueError):
                release.validate_tag(ref, '0.1.0')

    def test_provenance_rejects_changed_bytes_and_identity(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'dist').mkdir()
            wheel = root / 'dist/example.whl'
            wheel.write_bytes(b'wheel')
            (root / 'dist/example.tar.gz').write_bytes(b'source')
            fields = dict(version='0.1.0', commit='abc123', ref='refs/tags/v0.1.0')
            (root / 'provenance.json').write_text(json.dumps({**fields, 'sha256': release.artifact_hashes(root)}))
            release.check_manifest(root, **fields)
            with self.assertRaises(ValueError):
                release.check_manifest(root, **{**fields, 'commit': 'other'})
            wheel.write_bytes(b'modified')
            with self.assertRaises(ValueError):
                release.check_manifest(root, **fields)

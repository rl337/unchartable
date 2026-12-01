"""Check canonical skills and their discovery copies without claiming eval coverage."""
from pathlib import Path

root = Path(__file__).resolve().parents[1]
skills = sorted((root / '.cursor/skills').glob('*/SKILL.md'))
if not skills:
    raise SystemExit('No skills found')
for skill in skills:
    text = skill.read_text(encoding='utf-8')
    if not text.startswith('---\n') or '\nname:' not in text or '\ndescription:' not in text:
        raise SystemExit(f'Invalid skill frontmatter: {skill}')
    mirror = root / '.agents/skills' / skill.parent.name / 'SKILL.md'
    if not mirror.exists() or mirror.read_text(encoding='utf-8') != text:
        raise SystemExit(f'Skill discovery copy differs: {mirror}')
print(f'{len(skills)} skill discovery copies match canonical files.')

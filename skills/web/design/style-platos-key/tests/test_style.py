import json
from pathlib import Path
import unittest
from html.parser import HTMLParser

ROOT = Path(__file__).resolve().parents[5]
SKILL = ROOT / 'skills/web/design/style-platos-key'

class Page(HTMLParser):
    def __init__(self):
        super().__init__(); self.tags = []; self.ids = set(); self.refs = []
    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs); self.tags.append(tag)
        if 'id' in attrs: self.ids.add(attrs['id'])
        if tag == 'a' and attrs.get('href', '').startswith('#'): self.refs.append(attrs['href'][1:])
        if tag == 'img': assert 'alt' in attrs

class StyleSkillTest(unittest.TestCase):
    def test_skill_contract(self):
        text = (SKILL / 'SKILL.md').read_text()
        for term in ('name: style-platos-key', 'references/STYLE.md', 'assets/example.html', 'reduced-motion', 'standalone'):
            self.assertIn(term, text)
    def test_two_tier_registration(self):
        plugin = json.loads((ROOT / 'skills/web/design/.claude-plugin/plugin.json').read_text())
        market = json.loads((ROOT / '.claude-plugin/marketplace.json').read_text())
        self.assertIn('./style-platos-key', plugin['skills'])
        self.assertTrue(any(p['name'] == plugin['name'] and p['source'] == './web/design' and p['description'] == plugin['description'] for p in market['plugins']))
        for path in ('skills/web/meta/MAINTAINERS.md', 'skills/web/design/meta/MAINTAINERS.md', 'skills/web/design/style-platos-key/meta/MAINTAINERS.md'):
            self.assertTrue((ROOT / path).is_file(), path)
    def test_example_is_standalone_and_accessible(self):
        html = (SKILL / 'assets/example.html').read_text()
        page = Page(); page.feed(html)
        for tag in ('main', 'article', 'h1', 'figure', 'figcaption', 'style'):
            self.assertIn(tag, page.tags)
        self.assertTrue(set(page.refs) <= page.ids)
        self.assertIn('viewport', html)
        self.assertIn('prefers-reduced-motion', html)
        self.assertNotIn('<script src=', html)
        self.assertNotIn('<link rel="stylesheet"', html)

if __name__ == '__main__': unittest.main()

from __future__ import annotations

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _plugin_field(plugin_yaml: str, name: str) -> str:
    for line in plugin_yaml.splitlines():
        if line.startswith(name + ':'):
            value = line.split(':', 1)[1].strip()
            return value.strip('"').strip("'")
    raise AssertionError('missing field ' + name)


class ReleaseMetadataTests(unittest.TestCase):
    def test_plugin_and_skill_versions_match_changelog(self):
        plugin_yaml = (ROOT / 'plugin.yaml').read_text(encoding='utf-8')
        skill_md = (ROOT / 'research' / 'weekly-briefing-v2' / 'SKILL.md').read_text(encoding='utf-8')
        changelog = (ROOT / 'CHANGELOG.md').read_text(encoding='utf-8')
        version = _plugin_field(plugin_yaml, 'version')
        self.assertEqual(version, '5.3.7')
        self.assertRegex(skill_md, r'(?m)^version:\s*' + re.escape(version) + r'\s*$')
        self.assertIn('## ' + version + ' - ', changelog)

    def test_requires_hermes_declaration_includes_v1_1(self):
        plugin_yaml = (ROOT / 'plugin.yaml').read_text(encoding='utf-8')
        spec = _plugin_field(plugin_yaml, 'requires_hermes')
        self.assertEqual(spec, '>=0.21.3,<1.2')
        lower, upper = spec.split(',')

        def ver(text: str) -> tuple[int, ...]:
            return tuple(int(part) for part in text.lstrip('>=< ').split('.'))

        for version in ('0.21.3', '1.0.7', '1.1.0'):
            self.assertGreaterEqual(ver(version), ver(lower))
            self.assertLess(ver(version), ver(upper))
        for version in ('0.21.2', '1.2.0'):
            self.assertFalse(ver(lower) <= ver(version) < ver(upper))

    def test_readme_documents_same_range(self):
        readme = (ROOT / 'README.md').read_text(encoding='utf-8')
        self.assertIn('- Hermes `>=0.21.3,<1.2`', readme)
        self.assertNotIn('>=0.21.3,<1.1', readme)


if __name__ == '__main__':
    unittest.main(verbosity=2)

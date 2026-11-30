"""Product-map public CLI checks using an isolated project root and active releases."""
import json
from pathlib import Path
import subprocess
import sys

import pytest

from tests.test_product_case_maps_multi import release_sample


REPO = Path(__file__).resolve().parents[3]
POINTS = REPO / 'skills/test-point-discovery/scripts'
CASES = REPO / 'skill-packages/test-case-authoring/scripts'
UI_TEST = REPO / 'skills/ui-test'


def invoke(entry, *args):
    return subprocess.run([sys.executable, '-X', 'utf8', '-B', str(entry), *map(str, args)],
                          encoding='utf-8', capture_output=True)


@pytest.mark.parametrize('folder,kind,relative', [
    (POINTS, 'points', 'test-points/总测试点.md'),
    (CASES, 'cases', 'test-case/总功能测试用例.md')])
def test_location_requires_root_and_records_only_the_selected_target(tmp_path, folder, kind, relative):
    entry = folder / 'product_target.py'
    args = ['--group', 'demo', '--product', 'sample-product', '--kind', kind]
    missing = invoke(entry, *args)
    assert missing.returncode and '请提供项目根' in missing.stderr
    product = tmp_path / 'demo/sample-product'
    wrong = tmp_path / 'demo/other' / relative
    wrong.parent.mkdir(parents=True)
    wrong.write_bytes(b'original')
    invalid = invoke(entry, *args, '--project-root', tmp_path, '--target', wrong)
    assert invalid.returncode and '目标' in invalid.stderr
    assert wrong.read_bytes() == b'original' and not product.exists()
    success = invoke(entry, *args, '--project-root', tmp_path)
    assert success.returncode == 0, success.stderr
    record = json.loads((product / f'.product-target-{kind}.json').read_bytes())
    assert Path(record['target']) == product / relative
    assert record['project_group'] == 'demo' and record['product'] == 'sample-product'
    assert Path(record['project_root']) == tmp_path


def test_case_map_entry_reads_each_products_verified_active_release(tmp_path):
    root = tmp_path / 'workspace'
    root.mkdir()
    manifests = {}
    for product, title in [('sample-product', '查看记录'), ('other-product', '查询素材')]:
        branch = release_sample(tmp_path, product, ['records'], product=product, title=title)
        manifest = tmp_path / (product + '.json')
        manifest.write_text(json.dumps({
            'active_branches': [str(branch)], 'navigation': [
                {'path': ['demo', product, 'sample-system', 'records'], 'kind': 'page'}],
            'display_registry': {'modules': {'records': '记录管理'}}}), encoding='utf-8')
        manifests[product] = manifest
        args = ['--project-root', root, '--group', 'demo', '--product', product, '--ui-test', UI_TEST]
        result = invoke(CASES / 'product_case_map.py', *args, '--input', manifest)
        assert result.returncode == 0, result.stderr
        location = json.loads((root / 'demo' / product / '.product-target-cases.json').read_bytes())
        total = Path(location['target'])
        assert total == root / 'demo' / product / 'test-case/总功能测试用例.md'
        body = total.read_text(encoding='utf-8')
        assert f'[{title}]' in body or f'[P0 {title}]' in body
        assert (branch / 'views/human.md').resolve().as_uri() in body
        assert '受众正确' in (branch / 'views/human.md').read_text(encoding='utf-8')
        assert '受众正确' not in body
    before = total.read_bytes()
    invalid = invoke(CASES / 'product_case_map.py', *args, '--input', manifests['sample-product'])
    assert invalid.returncode and 'E_MAP_PRODUCT_SCOPE' in invalid.stderr
    assert before == total.read_bytes() and '查看记录' not in before.decode()
    (branch / 'views/human.md').write_text('stale view', encoding='utf-8')
    drift = invoke(CASES / 'product_case_map.py', *args, '--input', manifest)
    assert drift.returncode and 'E_MAP_HUMAN_VIEW_DRIFT' in drift.stderr
    assert total.read_bytes() == before


def test_separately_installed_location_checkers_keep_the_same_contract():
    assert (POINTS / 'product_target.py').read_bytes() == (CASES / 'product_target.py').read_bytes()

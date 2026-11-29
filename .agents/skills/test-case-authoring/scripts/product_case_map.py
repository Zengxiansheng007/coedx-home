"""Refresh the selected product's case map from its complete active branch set."""
import argparse
import json
from pathlib import Path
import sys

from product_target import add_location_arguments, record_target, resolve_target


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    add_location_arguments(parser)
    parser.add_argument('--ui-test', help='local ui-test Skill directory')
    parser.add_argument('--input', help='JSON release selection and navigation')
    args = parser.parse_args()
    try:
        location = resolve_target(args.project_root, args.group, args.product, 'cases', args.target)
        if not args.ui_test or not (Path(args.ui_test) / 'scripts/ui_test_core/product_case_maps.py').is_file():
            raise ValueError('请指定含生效发布校验器的 ui-test Skill 目录。')
        if not args.input:
            raise ValueError('请提供本产品完整的生效分支、导航与显示名输入文件。')
        sys.path.insert(0, str(Path(args.ui_test).resolve() / 'scripts'))
        from ui_test_core.product_case_maps import export_active_maps

        source = Path(args.input).resolve()
        data = json.loads(source.read_text(encoding='utf-8-sig'))
        branches = data['active_branches']
        if not isinstance(branches, list) or not all(isinstance(b, str) and b.strip() for b in branches):
            raise ValueError('active_branches 应为本产品完整生效分支路径列表')
        navigation = {tuple(row['path']): row['kind'] for row in data['navigation']}
        result = export_active_maps(
            [source.parent / b for b in branches], Path(location['target']).parent,
            navigation=navigation, display_registry=data.get('display_registry', {}),
            business_groups=data.get('business_groups'), dependency_details=data.get('dependency_details'),
            product_scope=(args.group, args.product))
        record_target(location)
        print(json.dumps(dict(location, cases=result['cases']), ensure_ascii=False))
    except (ImportError, AttributeError, KeyError, OSError, RuntimeError, TypeError, ValueError) as error:
        print(error, file=sys.stderr)
        return 2
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

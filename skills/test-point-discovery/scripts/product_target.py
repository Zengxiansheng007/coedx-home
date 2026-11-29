"""Validate the selected product location before a product map is written."""
import argparse
import json
import os
from pathlib import Path, PureWindowsPath
import re
import sys
import tempfile


TARGETS = {'points': 'test-points/总测试点.md', 'cases': 'test-case/总功能测试用例.md'}


def _part(value, label):
    if (not isinstance(value, str) or not value.strip() or value in ('.', '..')
            or re.search(r'[\\/<>:"|?*\x00-\x1f]', value) or value.endswith((' ', '.'))
            or PureWindowsPath(value).is_reserved()):
        raise ValueError(f'{label}必须是单层有效的目录名：{value!r}')
    return value


def resolve_target(project_root, project_group, product, kind, target=None):
    if not project_root:
        raise ValueError('请提供项目根的绝对路径。')
    root = Path(project_root)
    if not root.is_absolute() or not root.is_dir():
        raise ValueError(f'项目根必须是已存在的绝对目录：{root}')
    root = root.resolve()
    group_dir = root / _part(project_group, '项目组')
    product_dir = group_dir / _part(product, '产品')
    expected = product_dir / TARGETS[kind]
    for directory in (group_dir, product_dir, expected.parent):
        if directory.resolve() != directory or (directory.exists() and not directory.is_dir()):
            raise ValueError(f'目录目标被重定向或不是目录：{directory}')
    record_file = product_dir / f'.product-target-{kind}.json'
    for file in (expected, record_file):
        if file.resolve() != file or (file.exists() and not file.is_file()):
            raise ValueError(f'目标被重定向或不是普通文件：{file}')
    if target is not None and Path(target) != expected:
        raise ValueError(f'目标归属不符：收到 {target}，当前项目应为 {expected}')
    location = dict(project_root=str(root), project_group=project_group, product=product,
                    kind=kind, product_dir=str(product_dir), target=str(expected), record=str(record_file))
    if record_file.exists() and json.loads(record_file.read_text(encoding='utf-8')) != location:
        raise ValueError(f'目标与已有归属记录不符：{record_file}')
    return location


def record_target(location):
    record = Path(location['record'])
    if record.exists():
        if json.loads(record.read_text(encoding='utf-8')) != location:
            raise ValueError(f'目标与已有归属记录不符：{record}')
        return
    record.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=record.parent, delete=False) as stream:
        temporary = Path(stream.name)
    try:
        temporary.write_text(json.dumps(location, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        os.replace(temporary, record)
    finally:
        temporary.unlink(missing_ok=True)


def add_location_arguments(parser):
    parser.add_argument('--project-root')
    parser.add_argument('--group')
    parser.add_argument('--product')
    parser.add_argument('--target', help='optional exact absolute target to verify')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    add_location_arguments(parser)
    parser.add_argument('--kind', choices=TARGETS, required=True)
    args = parser.parse_args()
    try:
        location = resolve_target(args.project_root, args.group, args.product, args.kind, args.target)
        record_target(location)
        print(json.dumps(location, ensure_ascii=False))
    except (OSError, ValueError, RuntimeError) as error:
        print(error, file=sys.stderr)
        return 2
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

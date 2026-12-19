"""One verification entry for local development and GitHub Actions."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
import uuid

ROOT = Path(__file__).resolve().parents[1]
SKILLS = ('develop-system', 'grill-with-docs')
REPOSITORY_SKILLS = (*SKILLS, 'matt-research', 'test-case-authoring', 'jmeter-tps-writer', 'test-grill-me', 'create-skill', 'xmind-native')
SCRIPTS = ROOT / '.agents/skills/develop-system/scripts'
sys.path.insert(0, str(SCRIPTS))
from record_check import run_record


def files(root):
    if not root.is_dir() or not (root / 'SKILL.md').is_file():
        raise ValueError('Missing skill copy: ' + str(root))
    return {p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in root.rglob('*') if p.is_file() and '__pycache__' not in p.parts and p.suffix != '.pyc'}


def compare_copies(source, target):
    left, right = files(source), files(target)
    changed = [name for name in sorted(left.keys() | right.keys()) if left.get(name) != right.get(name)]
    if changed:
        raise ValueError(f'Copy mismatch {source} -> {target}: {changed}')
    print(f'IDENTICAL: {source} -> {target} ({len(left)} files)')


def installed_root():
    return Path(os.environ.get('CODEX_HOME', str(Path.home() / '.codex'))) / 'skills'


def stage(name, installed):
    if name == 'dependencies':
        import importlib.metadata
        import yaml
        actual = importlib.metadata.version('PyYAML')
        if actual != '6.0.3':
            raise ValueError('Install requirements-checks.txt; expected PyYAML 6.0.3, got ' + actual)
        print('PyYAML ' + actual)
    elif name == 'format':
        sys.path.insert(0, str(ROOT / 'tools/verification'))
        from skill_format import validate_skill
        roots = [ROOT / '.agents/skills', ROOT / 'skill-packages']
        if installed:
            roots.append(Path(installed))
        for root in roots:
            for skill in (SKILLS if installed and root == Path(installed) else REPOSITORY_SKILLS):
                valid, message = validate_skill(root / skill)
                if not valid:
                    raise ValueError(f'{root / skill}: {message}')
                print(f'VALID: {root / skill}: {message}')
    elif name == 'registry':
        from validate_registry import validate
        roots = [ROOT / '.agents/skills', ROOT / 'skill-packages']
        if installed:
            roots.append(Path(installed))
        for root in roots:
            path = root / 'develop-system/registry.json'
            data = json.loads(path.read_text(encoding='utf-8'))
            errors = validate(data, path.parent)
            if errors:
                raise ValueError('; '.join(errors))
            print(f'VALID: {path}: {len(data["skills"])} skills')
    elif name == 'copies':
        for skill in REPOSITORY_SKILLS:
            source = ROOT / '.agents/skills' / skill
            compare_copies(source, ROOT / 'skill-packages' / skill)
            if installed and skill in SKILLS:
                compare_copies(source, Path(installed) / skill)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--installed', nargs='?', const=str(installed_root()),
        help='Also require installed copies (defaults to CODEX_HOME/skills)')
    parser.add_argument('--output-dir', help='New result directory; never reuse previous results')
    parser.add_argument('--stage', choices=['dependencies', 'format', 'registry', 'copies'], help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.stage:
        stage(args.stage, args.installed)
        return 0
    output = Path(args.output_dir) if args.output_dir else ROOT / '.scratch/verification' / uuid.uuid4().hex
    output = output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    extra = ['--installed', args.installed] if args.installed else []
    def stage_command(name):
        return [sys.executable, '-B', str(Path(__file__).resolve()), '--stage', name, *extra]
    creator = ROOT / '.agents/skills/create-skill'
    commands = [
        ('dependencies', stage_command('dependencies')),
        ('workflow-tests', [sys.executable, '-B', '-m', 'unittest', 'discover', '-s', str(SCRIPTS), '-p', 'test_*.py', '-v']),
        ('verification-tests', [sys.executable, '-B', '-m', 'unittest', 'discover', '-s', str(ROOT / 'tools/verification'), '-p', 'test_*.py', '-v']),
        ('authoring-tests', [sys.executable, '-B', '-m', 'unittest', 'discover', '-s', str(ROOT / '.agents/skills/test-case-authoring/scripts'), '-p', 'test_*.py', '-v']),
        ('jmeter-writer-tests', [sys.executable, '-B', '-m', 'unittest', 'discover', '-s', str(ROOT / 'tests/jmeter-tps-writer'), '-v']),
        ('xmind-native-tests', [sys.executable, '-B', '-m', 'unittest', 'discover', '-s', str(ROOT / 'tests/xmind-native'), '-v']),
        ('creator-contract', [sys.executable, '-B', str(creator / 'scripts/validate_create_skill.py'),
                              str(creator), '--require-change-records', '--require-gate-contract']),
        ('creator-tests', [sys.executable, '-B', str(creator / 'scripts/test_create_skill.py')]),
        ('fixed-output', [sys.executable, '-B', '-m', 'unittest', 'discover',
                          '-s', str(creator / 'scripts'), '-p', 'test_fixed_output.py', '-v']),
        ('skill-format', stage_command('format')),
        ('registry', stage_command('registry')),
        ('copies', stage_command('copies')),
    ]
    records = []
    for name, command in commands:
        path = output / (name + '.json')
        record = run_record(command, ROOT, path)
        records.append({'name': name, 'status': record['status'], 'exit_code': record['exit_code'],
            'record': {'path': str(path), 'sha256': hashlib.sha256(path.read_bytes()).hexdigest()}})
        print(f'{name}: {record["status"]} (exit={record["exit_code"]})', flush=True)
    passed = all(r['status'] == 'passed' for r in records)
    summary = {'schema_version': 1, 'status': 'passed' if passed else 'failed',
        'scope': {'source': str(ROOT / '.agents/skills'), 'packages': str(ROOT / 'skill-packages'),
                  'installed': args.installed}, 'checks': records}
    (output / 'summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print('Results: ' + str(output / 'summary.json'))
    return 0 if passed else 1


if __name__ == '__main__':
    raise SystemExit(main())

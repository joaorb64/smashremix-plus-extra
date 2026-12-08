"""Run the frozen read-only V1 inspector with the existing locked YAML dependency."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).absolute().parents[2]
V1_PATH = ROOT / 'scripts/bomberman/inspect_grab_source_reach_v1.py'
V1_SHA = 'dd67a25f655eb538c9426091c582fa9251471f578eba7719b7e05648d2f3df23'


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-package', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    if sha(V1_PATH) != V1_SHA:
        raise ValueError('Frozen V1 inspector changed')
    own_sha = sha(__file__)
    site = ROOT / '.venv/Lib/site-packages'
    if not site.is_dir():
        raise ValueError('Existing locked dependency directory absent')
    before_path = list(sys.path)
    # Keep Blender's bundled compiled dependencies ahead of the locked venv.
    # This supplies missing pure-Python packages; no install or version change.
    if str(site) not in sys.path:
        sys.path.append(str(site))
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    from scripts.bomberman import inspect_grab_source_reach_v1 as V1
    import numpy
    import yaml
    dependency_files = {
        name: dict(path=str(Path(module.__file__).absolute()), sha256=sha(module.__file__))
        for name, module in (('yaml', yaml), ('numpy', numpy))
    }
    context = dict(schema='bomberman-readonly-source-inspector-dependency-context-v2',
                   passed=False, wrapper_sha256=own_sha, frozen_V1_sha256=V1_SHA,
                   locked_site_packages=str(site), sys_path_before=before_path,
                   sys_path_after_bootstrap=list(sys.path), dependency_modules=dependency_files,
                   no_dependency_install_or_upgrade=True, frozen_V1_globals_modified=False)
    print(json.dumps(dict(phase='locked-dependency-bootstrap-v2', **context)), flush=True)
    primary = None
    try:
        # Original guards, sampling and restoration run unchanged; no argv mutation.
        V1.main()
        context['passed'] = True
    except BaseException as error:
        primary = error
        context['exception'] = repr(error)
        raise
    finally:
        protected = sha(V1_PATH) == V1_SHA and sha(__file__) == own_sha
        protected = protected and all(sha(row['path']) == row['sha256']
                                      for row in dependency_files.values())
        context['wrapper_V1_and_declared_dependency_files_RAW_exact'] = protected
        if not protected:
            context['passed'] = False
        output = V1.path_checked(args.output, missing=True)
        if output.is_dir():
            with (output / 'dependency-context-v2.json').open('x', encoding='utf-8') as stream:
                json.dump(context, stream, indent=2)
                stream.write('\n')
        if not protected and primary is None:
            raise ValueError('Read-only inspector/dependency context changed')


if __name__ == '__main__':
    main()

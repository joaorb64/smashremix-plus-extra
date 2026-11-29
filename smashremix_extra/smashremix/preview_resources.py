"""Measure CSS dependency closures from the current injected resources."""
from pathlib import Path
import re
import struct


def align_sandbag_model_definition(source):
    """Publish Sandbag's own model root, matching its real Main dependencies."""
    pattern = r'(\bdefine_character\(SANDBAG,\s*CAPTAIN,\s*File.SANDBAG_MAIN,\s*0x0EB,\s*0,\s*)(?:0x14C|File.SANDBAG_CHARACTER)(\s*,)'
    result, count = re.subn(pattern, r'\1File.SANDBAG_CHARACTER\2', source)
    if count != 1:
        raise ValueError('Unrecognized Sandbag model definition; review the native File contract')
    return result


def allocation_sizes(source):
    table = source.split('alt_malloc_table:', 1)[1].split('alt_req_list:', 1)[0]
    sizes = []
    for line in table.splitlines():
        if not re.match(r'\s*dw\s+', line):
            continue
        expression = line.split('//', 1)[0].strip()[2:].strip()
        if not re.fullmatch(r'(?:0x[0-9a-fA-F]+|[0-9]+)(?:\s*\+\s*(?:0x[0-9a-fA-F]+|[0-9]+))*', expression):
            raise ValueError('Unsupported CSS allocation expression: ' + expression)
        sizes.append(sum(int(value.strip(), 0) for value in expression.split('+')))
    if len(sizes) < 13:
        raise ValueError('Incomplete CSS allocation table')
    return sizes


def measure_preview_plan(css_path, character_path, file_path, rom_path):
    """Keep the largest shared dependency family in slot zero, loaded once.

    Main files remain distinct. Their identical dependency sets are loaded in
    one transaction while the native File cache can deduplicate them. Other
    previews retain five interchangeable buffers and one-frame render grace.
    """
    from SSB import N64, SSBtbl
    css_path = Path(css_path)
    css = css_path.read_text(encoding='utf-8')
    character = Path(character_path).read_text(encoding='utf-8')
    resources = Path(file_path).read_text(encoding='utf-8')
    raw = Path(rom_path).read_bytes()
    table = SSBtbl.fromROM(N64(raw))
    sizes = allocation_sizes(css)
    files = {name: int(value, 0) for name, value in re.findall(
        r'^\s*constant (\w+)\((0x[0-9A-Fa-f]+|[0-9]+)\)', resources, re.M)}
    # Vanilla FTData is in the input ROM; added structs are authored by the
    # define_character calls, including extras and the final Remix polygons.
    mains = {}
    for fighter in range(27):
        pointer = struct.unpack_from('>I', raw, 0x92610 + fighter * 4)[0]
        mains[fighter] = struct.unpack_from('>I', raw, pointer - 0x80084800)[0]
    names = {name: int(value, 0) for name, value in re.findall(
        r'^\s*constant (\w+)\((0x[0-9A-Fa-f]+|[0-9]+)\)',
        character.split('scope id {', 1)[1].split('}', 1)[0], re.M)}
    next_id = 27
    for name, main in re.findall(r'^\s*define_character\((\w+),\s*\w+,\s*([^,]+),', character, re.M):
        if next_id == 28:
            next_id += 1  # native NONE clone, not a define_character call
        if main.startswith('File.'):
            main_id = files[main.removeprefix('File.')]
        elif re.fullmatch(r'0x[0-9A-Fa-f]+|[0-9]+', main.strip()):
            main_id = int(main, 0)
        else:
            raise ValueError('Unsupported CSS Main File expression: ' + main)
        names[name] = next_id
        mains[next_id] = main_id
        next_id += 1
    mains[28] = mains[0]
    if set(mains) != set(range(len(sizes))):
        raise ValueError('CSS allocation and generated fighter definitions disagree')
    requests = {}
    for name, filename in re.findall(r'^\s*add_alt_req_list\(Character.id.(\w+),\s*([^\)]+)\)', css, re.M):
        requests[names[name]] = (css_path.parent / (filename.strip() + '.req')).read_bytes()

    def closure(fighter, seen):
        main = mains[fighter]
        def visit(resource, root=False):
            if resource in seen:
                return 0
            if not 0 <= resource < len(table):
                raise ValueError('CSS dependency outside the current File table')
            seen.add(resource)
            entry = table[resource]
            payload = entry.data
            length = struct.unpack_from('>I', payload, 4)[0] if payload[:4] == b'vpk0' else len(payload)
            req = entry.idx
            if root and fighter in requests:
                req = requests[fighter][:len(req)]
                if len(req) != len(entry.idx):
                    raise ValueError('CSS alternate request list is too short')
            if len(req) % 2:
                raise ValueError('Odd CSS request list')
            return ((length + 15) & ~15) + sum(visit(i[0]) for i in struct.iter_unpack('>H', req))
        return visit(main, True)

    dependencies = {}
    for fighter in range(len(sizes)):
        if fighter == 28:
            continue
        seen = set()
        required = closure(fighter, seen)
        sizes[fighter] = max(sizes[fighter], required)
        dependencies[fighter] = frozenset(seen - {mains[fighter]})
    largest = max(dependencies, key=lambda i: sizes[i])
    family = sorted(i for i in dependencies if dependencies[i] == dependencies[largest])
    if not 1 <= len(family) <= 5:
        raise ValueError('Largest CSS family exceeds the owner/alias record capacity')
    seen = set()
    steps = [(i, (closure(i, seen) + 0x1000 + 15) & ~15) for i in family]
    return dict(sizes=sizes, preload_steps=steps,
                large_heap_size=sum(size for _, size in steps),
                heap_size=(max(size for i, size in enumerate(sizes) if i not in family) + 0x1000 + 15) & ~15)

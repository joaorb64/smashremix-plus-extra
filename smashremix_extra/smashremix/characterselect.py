"""Generate a bounded, on-demand character-select preview cache."""
from pathlib import Path
import re
from .preview_resources import allocation_sizes, measure_preview_plan


def scope_span(source: str, name: str) -> tuple[int, int]:
    match = re.search(r'\bscope ' + re.escape(name) + r'\s*:?\s*\{', source)
    if not match:
        raise ValueError('Missing CSS scope: ' + name)
    depth = 1
    end = match.end()
    # These scopes contain no quoted braces; comments do not participate.
    for line in source[end:].splitlines(keepends=True):
        code = line.split('//', 1)[0]
        for index, char in enumerate(code):
            depth += (char == '{') - (char == '}')
            if depth == 0:
                return match.start(), end + index + 1
        end += len(line)
    raise ValueError('Unclosed CSS scope: ' + name)


def patch_preview_allocator(source: str, plan=None) -> str:
    """Retain native model sizes; use six slots and leave room for late CSS setup.

    All previews, including IDs 0..11, load on demand. Slots use malloc rather
    than advancing the heap past its ceiling. Scene changes clear cache owners.
    Selection is deferred before the old preview is destroyed if all slots are
    still protected by live models or the previous/current rendered frame.
    """
    sizes = allocation_sizes(source)
    largest = sorted(set(sizes), reverse=True)
    large_heap_size = (largest[0] + 0x1000 + 15) & ~15
    heap_size = (largest[min(1, len(largest)-1)] + 0x1000 + 15) & ~15
    preload_steps = []
    if plan is not None:
        if len(plan['sizes']) != len(sizes):
            raise ValueError('Measured CSS allocation table has the wrong extent')
        start = source.index('alt_malloc_table:')
        end = source.index('alt_req_list:', start)
        values = iter(plan['sizes'])
        source = source[:start] + re.sub(r'(?m)^(\s*dw\s+)[^\n]+',
            lambda match: match[1] + hex(next(values)), source[start:end]) + source[end:]
        heap_size, large_heap_size = plan['heap_size'], plan['large_heap_size']
        preload_steps = plan['preload_steps']
    source, count = re.subn(r'constant HEAP_SIZE\([^\n]*\)',
                            f'constant HEAP_SIZE(0x{heap_size:08X})', source)
    if count != 1:
        raise ValueError('Expected one CSS heap size')
    source = re.sub(r'^\s*constant ACTIVE_HEAP_COUNT\([^\n]*\)\s*$', '', source, flags=re.M)
    source = source.replace(f'constant HEAP_SIZE(0x{heap_size:08X})',
                            f'constant HEAP_SIZE(0x{heap_size:08X})\n        constant LARGE_HEAP_SIZE(0x{large_heap_size:08X})\n        constant ACTIVE_HEAP_COUNT(6)')
    source=source.replace('    scope dynamic_css {',f'''    scope dynamic_css {{
        constant PRELOAD_COUNT({len(preload_steps)})
        preload_steps:; dw {', '.join(str(v) for step in preload_steps for v in step) or '0, 0'}
        cache_ready:; dw 0
        dispatching_preview:; dw 0
        last_preview_frame:; dw -1
        last_preview_sync_frame:; dw -1
        next_preview_port:; dw 0
        pending_ids:; dw -1, -1, -1, -1
        pending_screens:; db -1, -1, -1, -1
''',1)
    for name in ('load_additional_characters_', 'clear_first_obsolete_heap_slot_',
                 'initialize_dynamic_css_', 'get_heap_slot_for_char_id_',
                 'sync_slot_used_by_port', 'clear_expansion_expansion_ram_'):
        start, end = scope_span(source, name)
        source = source[:start] + source[end:]
    # Replace the threshold policy while retaining the native fighter-loader ABI.
    start, end = scope_span(source, 'dynamically_load_character_')
    dynamic = source[start:end]
    begin = dynamic.index('        // Custom heap Logic:')
    finish = dynamic.index('        // Get empty heap slot', begin)
    dynamic = dynamic[:begin] + '''        // Only CSS screens own the preview heaps. Other screens use their own loader.
        OS.read_byte(Global.current_screen, t7)
        addiu   t7, t7, -0x0010
        sltiu   t7, t7, 0x0005
        beqz    t7, _full_files
        nop

''' + dynamic[finish:]
    # Non-CSS construction must load the complete fighter graph and must not
    # consume or clear TagTeam's alternate heap, File count or CSS ownership.
    end_marker='        jr      ra\n        addu    s4, t5, t6                  // original line 2 (address of attribute data)'
    if dynamic.count(end_marker)!=1:raise ValueError('Missing native fighter constructor return')
    dynamic=dynamic.replace(end_marker,end_marker+'''
        _full_files:
        OS.save_registers()
        jal     0x800D786C
        lw      a0, 8(v0)
        OS.restore_registers()
        lw      t5, 0(t4)
        jr      ra
        addu    s4, t5, t6
''')
    # Already-loaded non-CSS actors must bypass ownership bookkeeping too.
    marker='        // t5 = address of main character file, or 0 if not loaded yet\n'
    if dynamic.count(marker)!=1:raise ValueError('Missing fighter load entry')
    dynamic=dynamic.replace(marker,marker+'''        OS.read_byte(Global.current_screen, t7)
        addiu   t7, t7, -0x10
        sltiu   t7, t7, 5
        beqz    t7, _full_files
        nop
''')
    begin = dynamic.index('        jal     get_free_heap_slot_')
    finish = dynamic.index('        lw      t0, 0x0000(v0)              // t0 = custom heap struct', begin)
    # The first matching lw is in a branch delay slot in the native source;
    # replace through the recycler call so slot size is checked on every load.
    finish = dynamic.index('        lw      t0, 0x0000(v0)              // t0 = custom heap struct', finish+1)
    dynamic = dynamic[:begin] + '''        // Slot 0 is reserved for the largest dependency set (currently Kirby).
        jal     clear_first_obsolete_heap_slot_
        lw      a0, 0x0008(v0)              // requested fighter, not port
''' + dynamic[finish:]
    # A missing slot is normally deferred by the ID getter before destruction.
    # Keep unusual direct callers on checked native malloc, never dereference 0.
    dynamic = dynamic.replace('        lw      t0, 0x0000(v0)              // t0 = custom heap struct\n\n        _use_alt_heap:',
        '''        beqz    v0, _no_slot
        nop
        lw      t0, 0x0000(v0)              // t0 = custom heap struct
        b       _use_alt_heap
        nop
        _no_slot:
        lw      ra, 0x0004(sp)
        lw      v0, 0x0008(sp)
        addiu   sp, sp, 0x0020
        b       _normal_load
        nop

        _use_alt_heap:''')
    if '_no_slot:' not in dynamic:
        raise ValueError('Missing dynamic loader slot handoff')
    source = source[:start] + dynamic + source[end:]
    # Both existing scan helpers must use the initialized slot count.
    for name in ('get_free_heap_slot_',):
        start, end = scope_span(source, name)
        block = re.sub(r'lli\s+t2, (?:0x0007|dynamic_css.ACTIVE_HEAP_COUNT - 1)',
                       'lli     t2, dynamic_css.ACTIVE_HEAP_COUNT - 1', source[start:end])
        source = source[:start] + block + source[end:]
    # Native CSS startup previously loaded all twelve original models before
    # initializing the cache. Skip that pass; constructors load only live models.
    start,end=scope_span(source,'load_character_model_')
    loader=source[start:end]
    marker='        // a0 = character id\n'
    if loader.count(marker)!=1:raise ValueError('Missing native CSS preload entry')
    loader=loader.replace(marker,marker+'''        OS.save_registers()
        OS.read_byte(Global.current_screen, t0)
        addiu   t0, t0, -0x0010
        sltiu   t0, t0, 5
        bnez    t0, _preview_css
        nop
        OS.restore_registers()
        j       0x800D786C
        nop
        _preview_css:
        OS.read_word(dynamic_css.cache_ready, t0)
        bnez    t0, _preview_load_ready
        nop
        OS.restore_registers()
        jr      ra
        lli     v0, 0
        _preview_load_ready:
        OS.restore_registers()
''')
    source=source[:start]+loader+source[end:]
    start, end = scope_span(source, 'get_character_id_')
    getter = source[start:end]
    marker = '        _end:\n        lw      t0, 0x0004(sp)'
    if getter.count(marker) != 1:
        raise ValueError('Missing CSS ID return guard')
    getter = getter.replace(marker, '''        _end:
        or      a0, v0, r0                 // proposed ID, before the caller destroys the old model
        jal     defer_unavailable_preview_
        lw      a1, 0x0014(sp)             // port
        lw      t0, 0x0004(sp)''')
    source = source[:start] + getter + source[end:]
    # Guard the four native preview-change callers too (including Random),
    # before committing the selected ID or destroying the existing object.
    start, end = scope_span(source, 'character_change_')
    change = source[start:end]
    callers = (
        ('vs', 't0', 'a0', 'sw      t0, 0x0048(a3)', '0x0020'),
        ('1p', 'v0', None, 'sw      v0, 0x0020(v1)', '0x0008'),
        ('training', 'a2', 'training', 'sw      a2, 0x0048(v1)', '0x0018'),
        ('bonus', 'v0', None, 'sw      v0, 0x0020(v1)', '0x0008'),
    )
    for mode, register, port, store, saved in callers:
        hook = re.compile(r'(jal\s+character_change_\._' + mode + r'[^\n]*\n)[ \t]*' + re.escape(store) + r'[^\n]*')
        change, count = hook.subn(r'\1        nop', change)
        if count != 1:
            raise ValueError('Missing CSS preview caller: ' + mode)
        if port == 'a0':
            port_load = 'lw      a1, 0x0010(sp)'
        elif port == 'training':
            port_load = 'lw      t0, 0x000C(sp)\n        lw      a1, 0x0080(t0)'
        else:
            port_load = 'lli     a1, 0'
        guard = f'''        OS.save_registers()
        or      a0, {register}, r0
        {port_load}
        jal     defer_unavailable_preview_
        nop
        lw      t0, {saved}(sp)
        beq     v0, t0, _{mode}_preview_ready
        nop
        OS.restore_registers()
        jr      ra
        nop
        _{mode}_preview_ready:
        OS.restore_registers()
        {store}
'''
        label = '        _' + mode + ':\n'
        if change.count(label) != 1:
            raise ValueError('Missing CSS change entry: ' + mode)
        change = change.replace(label, label + guard)
    source = source[:start] + change + source[end:]
    # Included inside CharacterSelect so the native names/ABI remain unchanged.
    _, insertion = scope_span(source, 'dynamic_css')
    source = source[:insertion] + '\n    include "ExtraCharacterSelect.asm"\n' + source[insertion:]
    return source


def patch_preview_file(path: Path, *, rom_path=None, character_path=None, file_path=None) -> None:
    path = Path(path)
    source = path.read_text(encoding='utf-8')
    plan = None
    if rom_path is not None:
        plan = measure_preview_plan(path, character_path, file_path, rom_path)
    path.write_text(patch_preview_allocator(source, plan), encoding='utf-8')

"""Keep legacy Gengar-only recolor hooks out of builds that omit Gengar."""
from pathlib import Path
import re


_HOOKS = (
    re.compile(r'^[ \t]*lli[ \t]+t9,[ \t]+Character\.id\.GENGAR[^\n]*\n'
               r'[ \t]*li[ \t]+v0,[ \t]+custom_display_lists_struct_mewtwo[^\n]*\n'
               r'[ \t]*beq[ \t]+t2,[ \t]+t9,[ \t]+_fix_mtwo[^\n]*\n', re.MULTILINE),
    re.compile(r'^[ \t]*li[ \t]+a1,[ \t]+custom_display_lists_struct_mewtwo[^\n]*\n'
               r'[ \t]*lli[ \t]+a2,[ \t]+Character\.id\.GENGAR[^\n]*\n'
               r'[ \t]*beq[ \t]+a0,[ \t]+a2,[ \t]+_clear[^\n]*\n'
               r'[ \t]*nop[^\n]*\n', re.MULTILINE),
)


def omit_unselected_gengar_hooks(source: str, selected_characters) -> str:
    if any(Path(name).name.casefold() == 'gengar' for name in selected_characters):
        return source
    for hook in _HOOKS:
        source = hook.sub('', source)
    if 'Character.id.GENGAR' in source:
        raise ValueError('Unrecognized Gengar recolor reference in a build without Gengar')
    return source


def omit_unselected_gengar_integrations(source_root: Path, selected_characters) -> list[str]:
    """Disable optional selectors without changing their instruction/delay slots.

    Fighter IDs are bytes. 0xFFFF is never a live fighter ID and is used only
    as the immediate in a known comparison load, never as a table index or a
    replacement character definition. Preserve legacy Gengar behavior exactly
    whenever the actual package is selected.
    """
    if any(Path(name).name.casefold() == 'gengar' for name in selected_characters):
        return []
    changed = []
    for path in source_root.rglob('*.asm'):
        source = path.read_text(encoding='utf-8')
        if 'Character.id.GENGAR' not in source and 'Gengar.apply_costume_' not in source:
            continue
        patched = re.sub(
            r'^[ \t]*set_charged_smash_attacks\(Character\.id\.GENGAR, entry_mewtwo\)[^\n]*\n',
            '', source, flags=re.MULTILINE)
        patched = re.sub(
            r'^[ \t]*Character\.table_patch_start\(fighter_DK_mode, Character\.id\.GENGAR, 0x4\)\n'
            r'[ \t]*db 0x7, 0x4, 0xC, 0x0;[^\n]*OS\.patch_end\(\);[^\n]*\n',
            '', patched, flags=re.MULTILINE)
        patched = re.sub(
            r'^[ \t]*db 0, 0, 0, 0; dh Character\.id\.GENGAR;[ \t]+dh 7[^\n]*\n',
            '', patched, flags=re.MULTILINE)
        patched = re.sub(
            r'^([ \t]*(?:lli|ori|addiu)[ \t]+[^\n]*,[ \t]*)Character\.id\.GENGAR([^\n]*)$',
            r'\g<1>0xFFFF\2', patched, flags=re.MULTILINE)
        patched = re.sub(r'^([ \t]*)jal[ \t]+Gengar\.apply_costume_[^\n]*$',
                         r'\1nop // optional Gengar costume callback omitted',
                         patched, flags=re.MULTILINE)
        if 'Character.id.GENGAR' in patched:
            raise ValueError(f'Unrecognized optional Gengar integration: {path}')
        if any('Gengar.' in line.split('//', 1)[0] for line in patched.splitlines()):
            raise ValueError(f'Unrecognized optional Gengar callback: {path}')
        if patched != source:
            path.write_text(patched, encoding='utf-8')
            changed.append(str(path))
    return changed

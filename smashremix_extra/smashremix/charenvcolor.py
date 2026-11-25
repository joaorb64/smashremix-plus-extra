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

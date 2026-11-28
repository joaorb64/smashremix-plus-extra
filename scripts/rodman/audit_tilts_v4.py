"""Unchanged strict524 world/contact math with the saved Rodman XYZ convention."""
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.rodman import audit_tilts as A
from scripts.rodman import tilt_branch_export as E


if __name__=='__main__':
    if A.sha(A.__file__)!='bad3d0e9f687259cae1a7e397fbee3c49af44828dcf609074dfd0bbb494b0ba0':raise ValueError('Exact unchanged524 independent audit math required')
    args=sys.argv[sys.argv.index('--')+1:];study=Path(args[args.index('--study')+1]);author=A.read(study/'authoring.json');convention=author.get('source_saved_branch_convention',{})
    if not author['pass_all']or convention.get('schema')!=E.SCHEMA or convention.get('export_helper_sha256')!=A.sha(E.__file__)or not convention.get('all_channels_from_actual_evaluated_source_matrices'):raise ValueError('Actual completed source-saved V4 branch-reference author receipt required')
    A.export_action=E.export_action
    A.main()

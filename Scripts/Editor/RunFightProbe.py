"""Run a fight probe in the live greybox through local Unreal MCP."""

import argparse
import json
from pathlib import Path

from RunGreyboxGate import Editor


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('task', choices=('T018', 'T019', 'T020', 'T021', 'T022', 'T023', 'T024', 'T025', 'T026', 'T027', 'T028', 'T029', 'T030', 'T031', 'T032', 'T033', 'T034', 'T035', 'T036', 'T037', 'T041', 'T042', 'T043', 'JumpCadence'))
    parser.add_argument('--port', type=int, default=8001)
    parser.add_argument('--output', type=Path, default=Path('Saved/Automation/FightProbes'))
    args = parser.parse_args()
    editor = Editor(args.port)
    app = 'EditorToolset.EditorAppToolset'
    level = 'EditorToolset.LevelToolset'
    stage = '/Game/Fight/Maps/Lvl_FightGreybox'
    if editor.value(editor.tool(app, 'IsPIERunning')):
        raise RuntimeError('Stop the active PIE session before running a probe')
    if editor.value(editor.tool(level, 'GetCurrentLevel')) != stage:
        editor.tool(level, 'LoadLevel', {'levelPath': stage, 'unsavedChangesPolicy': 'Fail'})
    args.output.mkdir(parents=True, exist_ok=True)
    editor.tool(app, 'StartPIE')
    try:
        result = editor.probe(args.task, args.output.resolve())
    finally:
        editor.tool(app, 'StopPIE')
    result['pie_stopped'] = not editor.value(editor.tool(app, 'IsPIERunning'))
    if not result['pie_stopped']:
        raise RuntimeError('PIE did not stop after the probe')
    report = args.output / f'{args.task}-Greybox-PIE.json'
    report.write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    print(f'{args.task} passed. Evidence: {report}')


if __name__ == '__main__':
    main()

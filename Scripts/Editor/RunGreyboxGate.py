"""Run ten play/stop cycles in an idle UE 5.9 editor with local Unreal MCP enabled."""

import argparse
import base64
import json
import re
from pathlib import Path
from urllib.request import ProxyHandler, Request, build_opener


class Editor:
    def __init__(self, port):
        self.url = f'http://127.0.0.1:{port}/mcp'
        self.open = build_opener(ProxyHandler({})).open
        self.headers = {'Content-Type': 'application/json', 'Accept': 'application/json, text/event-stream'}
        self.sequence = 0
        result = self.request('initialize', {
            'protocolVersion': '2025-03-26', 'capabilities': {},
            'clientInfo': {'name': 'FighterPrototype greybox gate', 'version': '1'},
        })
        self.headers['MCP-Protocol-Version'] = result['protocolVersion']
        self.request('notifications/initialized', notification=True)

    def request(self, method, params=None, notification=False):
        self.sequence += 1
        payload = {'jsonrpc': '2.0', 'method': method}
        if params is not None:
            payload['params'] = params
        if not notification:
            payload['id'] = self.sequence
        with self.open(Request(self.url, json.dumps(payload).encode(), self.headers), timeout=50) as response:
            session = response.getheader('Mcp-Session-Id')
            if session:
                self.headers['Mcp-Session-Id'] = session
            if notification:
                return None
            if 'text/event-stream' in response.getheader('Content-Type', ''):
                for line in response:
                    if line.startswith(b'data:'):
                        item = json.loads(line[5:])
                        if item.get('id') == self.sequence:
                            break
                else:
                    raise RuntimeError('Unreal MCP disconnected before replying')
            else:
                item = json.load(response)
        if 'error' in item:
            raise RuntimeError(item['error'])
        return item['result']

    def tool(self, toolset, name, args=None):
        result = self.request('tools/call', {'name': 'call_tool', 'arguments': {
            'toolset_name': toolset, 'tool_name': name, 'arguments': args or {},
        }})
        if result.get('isError'):
            raise RuntimeError(result['content'])
        return result

    @staticmethod
    def value(result):
        return (result.get('structuredContent') or json.loads(result['content'][0]['text']))['returnValue']

    def probe(self, task, output_dir=None):
        script = Path(__file__).with_name(f'Verify{task}.py').read_text(encoding='utf-8')
        if task not in ('T027', 'T028', 'T029', 'T030'):
            script = """_probe_world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
_probe_mode = unreal.GameplayStatics.get_game_mode(_probe_world)
if hasattr(_probe_mode, 'get_match_phase'):
    for _probe_tick in range(1500):
        if _probe_mode.get_match_phase() == unreal.FightMatchPhase.FIGHTING:
            break
        await asyncio.sleep(0)
    assert _probe_mode.get_match_phase() == unreal.FightMatchPhase.FIGHTING
""" + script
        if output_dir is not None:
            script = f'probe_output_dir = {output_dir.as_posix()!r}\n' + script
        return json.loads(self.value(self.tool('editor_toolset.toolsets.python_scripting.PythonScriptingTools',
            'execute_python', {'script': {'language': 'Python', 'content': script}})))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port', type=int, default=8000, choices=range(1, 65536), metavar='PORT')
    parser.add_argument('--output', type=Path, default=Path('Saved/Automation/GreyboxGate'))
    args = parser.parse_args()
    base = Path(__file__).resolve().parents[2]
    log = base / 'Saved/Logs/FighterPrototype.log'
    initial_size = log.stat().st_size
    args.output.mkdir(parents=True, exist_ok=True)

    editor = Editor(args.port)
    app = 'EditorToolset.EditorAppToolset'
    level = 'EditorToolset.LevelToolset'
    stage = '/Game/Fight/Maps/Lvl_FightGreybox'
    if editor.value(editor.tool(app, 'IsPIERunning')):
        raise RuntimeError('Stop the active PIE session before running the gate')
    if editor.value(editor.tool(level, 'GetCurrentLevel')) != stage:
        editor.tool(level, 'LoadLevel', {'levelPath': stage, 'unsavedChangesPolicy': 'Fail'})

    cases = {1: 'T010', 2: 'T011', 9: 'T010', 10: 'T011'}
    cycles = []
    for cycle in range(1, 11):
        editor.tool(app, 'StartPIE')
        try:
            result = editor.probe('T012')
            result['cycle'] = cycle
            if cycle in cases:
                result['scenario'] = {cases[cycle]: editor.probe(cases[cycle])}
            if cycle in (1, 10):
                shot = editor.tool('SceneCaptureToolset.SceneCaptureToolset', 'CaptureGameViewport', {
                    'world': {'refPath': result['world']}, 'maxResolution': 1200,
                })
                png = next(item['data'] for item in shot['content'] if item['type'] == 'image')
                name = f'T012-Cycle{cycle:02}-PIE.png'
                (args.output / name).write_bytes(base64.b64decode(png))
                result['screenshot'] = name
        finally:
            editor.tool(app, 'StopPIE')
        result['pie_stopped'] = not editor.value(editor.tool(app, 'IsPIERunning'))
        if not result['pie_stopped']:
            raise RuntimeError(f'PIE was still active after cycle {cycle}')
        cycles.append(result)
        print(f'PIE cycle {cycle}/10 passed', flush=True)

    with log.open('rb') as stream:
        stream.seek(initial_size)
        new_log = stream.read().decode('utf-8', errors='replace')
    errors = re.findall(r'\b(Log\w+): Error:', new_log)
    warnings = sorted(set(re.findall(r'\b(Log\w+): Warning:', new_log)))
    evidence = {
        'stage': stage, 'cycles': cycles, 'engine_error_categories': errors,
        'engine_warning_categories': warnings, 'physical_input_devices': 'NOT RUN',
        'owner_playtest': 'NOT RUN',
    }
    (args.output / 'T012-Greybox-Gate.json').write_text(json.dumps(evidence, indent=2) + '\n', encoding='utf-8')
    if errors or any(token in new_log for token in ('Fatal error:', 'Ensure condition failed:', 'Assertion failed:')):
        raise RuntimeError('Unreal logged runtime errors during the PIE gate. See Saved/Logs/FighterPrototype.log')
    print(f'10/10 cycles passed. Warning categories: {warnings}')


if __name__ == '__main__':
    main()

# Run through Unreal MCP execute_python in greybox PIE.
gs = unreal.GameplayStatics
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
pc = gs.get_player_controller(world, 0)
a, b = [gs.get_player_pawn(world, i) for i in (0, 1)]
stats = a.get_editor_property('shared_stats')
assert stats == b.get_editor_property('shared_stats') and stats.get_editor_property('input_buffer_frames') == 6
assert a.get_editor_property('shared_normals') == b.get_editor_property('shared_normals')
gs.get_game_mode(world).set_combat_debug_enabled(True)

def send(key, event):
    unreal.SystemLibrary.execute_console_command(world, f'Fight.TestViewportInput {key} {event}', pc)

def snapshot():
    return [fighter.get_combat_input_debug() for fighter in (a, b)]

async def wait_for(test):
    for _ in range(50):
        result = snapshot()
        if test(result):
            return result
        await asyncio.sleep(0)
    raise AssertionError(snapshot())

send('S', 'press')
p1 = await wait_for(lambda x: 'Crouch+@' in x[0])
assert 'Crouch' not in p1[1] and 'held=0x2' in p1[0], p1
send('S', 'release')
ordered = await wait_for(lambda x: 'Crouch-@' in x[0])
assert 0 < ordered[0].find('Crouch+@') < ordered[0].find('Crouch-@'), ordered
assert 'held=0x0' in ordered[0], ordered
await asyncio.sleep(0.18)
expired = snapshot()
assert all('Crouch' not in line for line in expired), expired
send('Gamepad_DPad_Down', 'press')
p2 = await wait_for(lambda x: 'Crouch+@' in x[1])
assert 'Crouch' not in p2[0] and 'held=0x2' in p2[1], p2
send('Gamepad_DPad_Down', 'release')
await asyncio.sleep(0.15)
send('D', 'press')
send('Gamepad_DPad_Left', 'press')
forward = await wait_for(lambda x: all('Forward' in line for line in x))
send('D', 'release')
send('Gamepad_DPad_Left', 'release')
neutral = await wait_for(lambda x: all('Neutral' in line for line in x))
{'world': world.get_path_name(), 'p1_only': p1, 'ordered_edges': ordered,
 'expired': expired, 'p2_only': p2, 'mirrored_forward': forward, 'released_to_neutral': neutral}

# Run through Unreal MCP in a clean greybox PIE session.
gs = unreal.GameplayStatics
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
mode = gs.get_game_mode(world)
pc = gs.get_player_controller(world, 0)
fighters = [gs.get_player_pawn(world, i) for i in (0, 1)]
a, b = fighters
state = unreal.FightCombatState
clips = [f.get_component_by_class(unreal.CapsuleComponent) for f in fighters]
floor = [f.get_actor_location().z for f in fighters]
asset = a.get_editor_property('shared_normals')
assert asset and asset == b.get_editor_property('shared_normals')
moves = {str(m.input_label): m for m in asset.get_editor_property('moves')}
down = ('S', 'Gamepad_DPad_Down')
jump = ('W', 'Gamepad_FaceButton_Bottom')
kick = ('U', 'Gamepad_FaceButton_Right')
max_abs_y = [0.0, 0.0]

def send(keys, event):
    for key in keys:
        unreal.SystemLibrary.execute_console_command(world, f'Fight.TestViewportInput {key} {event}', pc)

def both(expected):
    return all(f.get_combat_state() == expected for f in fighters)

async def wait_for(check, label):
    for _ in range(1000):
        for i, f in enumerate(fighters):
            max_abs_y[i] = max(max_abs_y[i], abs(f.get_actor_location().y))
        if check():
            return
        await asyncio.sleep(0)
    raise AssertionError((label, mode.get_combat_frame(), [f.get_combat_state() for f in fighters]))

async def start_kicks(label):
    prior = [f.get_last_normal_instance_id() for f in fighters]
    send(kick, 'press')
    await wait_for(lambda: all(f.get_last_normal_instance_id() == p + 1 for f, p in zip(fighters, prior)), label)
    send(kick, 'release')
    assert all(f.get_last_normal() == moves[label].move for f in fighters)
    starts = [f.get_last_normal_start_frame() for f in fighters]
    assert starts[0] == starts[1]
    return starts[0]

send(down, 'press')
await wait_for(lambda: both(state.CROUCH), 'crouch')
start_c = await start_kicks('cLK')
send(down, 'release')
await wait_for(lambda: both(state.NORMAL_ACTIVE), 'cLK active')
assert all(c.get_unscaled_capsule_half_height() < 60 for c in clips)
await wait_for(lambda: both(state.IDLE), 'cLK and deferred standing complete')
await start_kicks('LK')
await wait_for(lambda: both(state.IDLE), 'standing kick')
send(jump, 'press')
await wait_for(lambda: both(state.JUMP), 'jump')
send(jump, 'release')
start_j = await start_kicks('jLK')
await wait_for(lambda: both(state.NORMAL_ACTIVE), 'jLK active')
assert all(f.get_actor_location().z - z > 15 for f, z in zip(fighters, floor))
await wait_for(lambda: both(state.IDLE), 'jump attack landed')

send(jump, 'press')
await wait_for(lambda: both(state.JUMP), 'late jump')
send(jump, 'release')
await wait_for(lambda: all(f.get_velocity().z < 0 and 20 < f.get_actor_location().z-z <= 52
                           for f, z in zip(fighters, floor)), 'late falling attack window')
late = await start_kicks('jLK')
await wait_for(lambda: both(state.NORMAL_RECOVERY), 'landing recovery')
assert all(abs(f.get_actor_location().z-z) < 1 for f, z in zip(fighters, floor))
land = mode.get_combat_frame()
assert land - late <= moves['jLK'].startup_frames
await wait_for(lambda: both(state.IDLE), 'landing recovery complete')
assert max_abs_y == [0, 0]

{'world': world.get_path_name(), 'shared_asset': asset.get_path_name(), 'moves': sorted(moves),
 'crouching_started_at': start_c, 'jumping_started_at': start_j, 'late_air_started_at': late,
 'landing_recovery_observed_at': land, 'max_abs_y_cm': max_abs_y}

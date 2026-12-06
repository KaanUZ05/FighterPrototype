# Run through Unreal MCP execute_python in greybox PIE.
from pathlib import Path

gs = unreal.GameplayStatics
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
mode = gs.get_game_mode(world)
pc = gs.get_player_controller(world, 0)
a, b = [gs.get_player_pawn(world, slot) for slot in (0, 1)]
state = unreal.FightCombatState

def command(text):
    unreal.SystemLibrary.execute_console_command(world, text, pc)

async def wait_for(check, field):
    for _ in range(600):
        if check():
            return
        await asyncio.sleep(0)
    raise AssertionError((field, a.get_combat_state(), b.get_combat_state(), mode.get_combat_debug_box_count()))

async def screenshot(name, expected_size=None):
    path = (Path(unreal.Paths.project_dir()) / f'reports/evidence/{name}.png').resolve()
    for _ in range(3):
        await asyncio.sleep(0.25)
        previous = path.stat().st_mtime_ns if path.exists() else None
        command(f'shot showui filename="{path.as_posix()}" -nosuffix')
        for _ in range(60):
            if path.exists() and path.stat().st_mtime_ns != previous:
                header = path.read_bytes()[:24]
                size = (int.from_bytes(header[16:20], 'big'), int.from_bytes(header[20:24], 'big'))
                if expected_size is None or size == expected_size:
                    return f'reports/evidence/{name}.png', size
                break
            await asyncio.sleep(0.035)
    raise AssertionError(f'No comparable PIE screenshot {path}')

async def place():
    for fighter, x in ((a, -45), (b, 45)):
        fighter.set_actor_location(unreal.Vector(x, 0, fighter.get_actor_location().z), False, True)
    frame = mode.get_combat_frame()
    await wait_for(lambda: mode.get_combat_frame() >= frame + 2, 'facing')

async def heavy_punch(box_count):
    await place()
    command('Fight.TestViewportInput K press')
    await wait_for(lambda: a.get_combat_state() == state.NORMAL_STARTUP, 'startup')
    during_startup = mode.get_combat_debug_box_count()
    assert during_startup == box_count
    command('Fight.TestViewportInput K release')
    await wait_for(lambda: a.get_combat_state() == state.NORMAL_ACTIVE and b.get_combat_state() == state.HITSTUN, 'contact')
    return during_startup, b.get_last_received_impact()

def snapshot():
    return [mode.get_combat_frame(), mode.get_hitstop_remaining(), a.get_health(), b.get_health(),
            a.get_combat_state(), b.get_combat_state(), a.get_actor_location(), b.get_actor_location()]

assert not mode.is_combat_debug_enabled() and mode.get_combat_debug_box_count() == 0
command('Fight.CombatDebug 1')
assert mode.is_combat_debug_enabled() and mode.get_combat_debug_box_count() == 4
startup_count, visible_hit = await heavy_punch(4)
assert gs.set_game_paused(world, True)
try:
    frozen = snapshot()
    active_count = mode.get_combat_debug_box_count()
    assert active_count == 5
    on_capture, on_size = await screenshot('T021-BoxesOn-PIE')
    command('Fight.CombatDebug 0')
    hidden_count = mode.get_combat_debug_box_count()
    assert not mode.is_combat_debug_enabled() and hidden_count == 0 and snapshot() == frozen
    off_capture, _ = await screenshot('T021-BoxesOff-PIE', on_size)
    command('Fight.CombatDebug 1')
    assert mode.get_combat_debug_box_count() == 5 and snapshot() == frozen
finally:
    assert gs.set_game_paused(world, False)
await wait_for(lambda: a.get_combat_state() == state.NORMAL_RECOVERY, 'recovery')
recovery_count = mode.get_combat_debug_box_count()
assert recovery_count == 4
await wait_for(lambda: a.get_combat_state() == b.get_combat_state() == state.IDLE, 'before no-overlay comparison')
command('Fight.CombatDebug 0')
_, hidden_hit = await heavy_punch(0)
assert mode.get_combat_debug_box_count() == 0

def impact_values(impact):
    return [impact.damage, impact.hitstun_frames, impact.hitstop_frames, impact.knockback_x]

assert impact_values(visible_hit) == impact_values(hidden_hit)
{'world': world.get_path_name(), 'same_paused_frame': frozen[0], 'startup_boxes': startup_count,
 'active_boxes': active_count, 'recovery_boxes': recovery_count, 'disabled_boxes': hidden_count,
 'impact_damage_stun_stop_knockback_on': impact_values(visible_hit),
 'impact_damage_stun_stop_knockback_off': impact_values(hidden_hit),
 'boxes_on': on_capture, 'boxes_off': off_capture}

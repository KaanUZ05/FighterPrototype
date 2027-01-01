# Exercise warning, activation, range and cleanup in the live greybox.
from pathlib import Path

gs = unreal.GameplayStatics
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
mode = gs.get_game_mode(world)
pc = gs.get_player_controller(world, 0)
a, b = [gs.get_player_pawn(world, slot) for slot in (0, 1)]
arc, sigil = [f.get_editor_property('special_moves').get_editor_property('slots')[1] for f in (a, b)]
state = unreal.FightCombatState

def command(text):
    unreal.SystemLibrary.execute_console_command(world, text, pc)

async def until(check, label):
    for _ in range(1500):
        if check():
            return
        await asyncio.sleep(0)
    raise AssertionError((label, mode.get_combat_frame(), a.get_health(), b.get_health(),
                          a.get_combat_state(), b.get_combat_state()))

async def frames(count):
    target = mode.get_combat_frame() + count
    await until(lambda: mode.get_combat_frame() >= target, 'frame advance')

async def place(x_a, x_b):
    for fighter, x in ((a, x_a), (b, x_b)):
        fighter.set_actor_location(unreal.Vector(x, 0, fighter.get_actor_location().z), False, True)
    await frames(2)

async def cast(fighter, key):
    await until(lambda: fighter.get_combat_state() == state.IDLE and
                fighter.get_special_cooldown_frames(1, mode.get_combat_frame()) == 0, 'slot two ready')
    instance = fighter.get_last_special_instance_id() + 1
    command(f'Fight.TestViewportInput {key} press')
    await until(lambda: fighter.get_last_special_instance_id() == instance, 'slot two startup')
    command(f'Fight.TestViewportInput {key} release')

await until(lambda: mode.get_match_phase() == unreal.FightMatchPhase.FIGHTING, 'countdown')
await place(49, 225)
await cast(b, 'Gamepad_RightTrigger')
assert b.is_special_warning_active() and a.get_health() == 1000
project = Path(unreal.Paths.project_dir()).resolve()
path = Path(probe_output_dir) / 'T035-Sigil-PIE.png'
relative = path.relative_to(project).as_posix() if path.is_relative_to(project) else path.as_posix()
previous = path.stat().st_mtime_ns if path.exists() else None
await frames(10)
assert b.is_special_warning_active() and a.get_health() == 1000
command(f'shot showui filename="{path.as_posix()}" -nosuffix')
await place(49, 350)
assert b.is_special_warning_active() and a.get_health() == 1000
await until(lambda: a.get_health() == 1000 - sigil.damage, 'sigil hits old anchor')
sigil_hit = a.get_last_received_impact()
sigil_frame = sigil_hit.contact.frame - b.get_last_special_start_frame()
assert str(sigil_hit.contact.special_move) == 'DelayedSigil' and sigil_frame == sigil.startup_frames
assert not b.is_special_warning_active()
await until(lambda: a.get_combat_state() == b.get_combat_state() == state.IDLE, 'sigil recovery')
assert a.get_health() == 1000 - sigil.damage and b.get_health() == 1000
assert path.exists() and path.stat().st_mtime_ns != previous

await place(-200, 200)
await cast(a, 'P')
await until(lambda: a.get_combat_state() == state.IDLE, 'out-of-range pulse recovers')
assert b.get_health() == 1000
await place(-48, 48)
await cast(a, 'P')
await until(lambda: b.get_health() == 1000 - arc.damage, 'close pulse hits')
arc_hit = b.get_last_received_impact()
arc_frame = arc_hit.contact.frame - a.get_last_special_start_frame()
assert str(arc_hit.contact.special_move) == 'ArcPulse' and arc_frame == arc.startup_frames
await until(lambda: a.get_combat_state() == b.get_combat_state() == state.IDLE, 'pulse recovery')
assert b.get_health() == 1000 - arc.damage

await place(49, 225)
await cast(b, 'Gamepad_RightTrigger')
assert b.is_special_warning_active()
command('Fight.TestRoundFrames 3')
await until(mode.is_round_ended, 'round ends during warning')
assert not b.is_special_warning_active() and mode.reset_round()
assert not b.is_special_warning_active() and [a.get_health(), b.get_health()] == [1000, 1000]
assert b.get_last_special_instance_id() == 0
{'world': world.get_path_name(), 'sigil_frame': sigil_frame, 'sigil_damage': sigil_hit.damage,
 'warning_visible': True, 'anchor_stays_fixed': True, 'arc_frame': arc_frame, 'arc_damage': arc_hit.damage,
 'far_arc_whiff': True, 'one_hit_per_skill': True, 'warning_cleared_on_round_end': True,
 'screenshot': relative}

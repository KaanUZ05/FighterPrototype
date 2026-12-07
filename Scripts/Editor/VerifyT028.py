# Run through Unreal MCP in a clean greybox PIE session.
from pathlib import Path

gs = unreal.GameplayStatics
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
mode = gs.get_game_mode(world)
pc = gs.get_player_controller(world, 0)
a, b = [gs.get_player_pawn(world, i) for i in (0, 1)]
hud = mode.get_fight_hud()
assert hud and hud.is_in_viewport()
phase = unreal.FightMatchPhase
state = unreal.FightCombatState
asset = a.get_editor_property('shared_normals')
heavy_kick = next(m.damage for m in asset.get_editor_property('moves') if str(m.input_label) == 'HK')

def command(text):
    unreal.SystemLibrary.execute_console_command(world, text, pc)

async def until(check, label):
    for _ in range(1500):
        if check():
            return
        await asyncio.sleep(0)
    raise AssertionError((label, mode.get_combat_frame(), a.get_combat_state(), b.get_combat_state()))

def snapshot():
    values = [hud.get_displayed_health(i) for i in (0, 1)]
    timer = hud.get_displayed_seconds()
    score = [int(field.strip()) for field in hud.get_displayed_score().split('–')]
    assert values == [a.get_health(), b.get_health()]
    assert timer == (mode.get_round_frames_remaining() + 59) // 60
    assert score == [mode.get_round_wins(i) for i in (0, 1)]
    return {'health': values, 'time': timer, 'score': score, 'message': hud.get_displayed_message(), 'cue': hud.get_displayed_cue()}

async def place(gap=78):
    for fighter, x in ((a, -gap/2), (b, gap/2)):
        fighter.set_actor_location(unreal.Vector(x, 0, fighter.get_actor_location().z), False, True)
    frame = mode.get_combat_frame()
    await until(lambda: mode.get_combat_frame() >= frame + 2, 'facing')

async def hit(key):
    previous = a.get_last_normal_instance_id()
    command(f'Fight.TestViewportInput {key} press')
    await until(lambda: a.get_last_normal_instance_id() == previous+1, key)
    command(f'Fight.TestViewportInput {key} release')
    await until(lambda: a.get_last_contact().instance_id == previous+1, key+' contact')

await until(lambda: mode.get_match_phase() == phase.FIGHTING, 'opening countdown')
starting = snapshot()
assert starting['health'] == [1000, 1000]
await place()
for key in ('J', 'U', 'K'):
    await hit(key)
combo = snapshot()
assert combo['health'] == [1000, 870] and combo['cue'] == '3 HIT COMBO'

assert gs.set_game_paused(world, True)
try:
    relative = 'reports/evidence/T028-HUD-PIE.png'
    path = (Path(unreal.Paths.project_dir()) / relative).resolve()
    previous = path.stat().st_mtime_ns if path.exists() else None
    await asyncio.sleep(0.25)
    command(f'shot showui filename="{path.as_posix()}" -nosuffix')
    for _ in range(60):
        if path.exists() and path.stat().st_mtime_ns != previous:
            break
        await asyncio.sleep(0.035)
    assert path.exists() and path.stat().st_mtime_ns != previous
finally:
    assert gs.set_game_paused(world, False)

while not mode.is_round_ended():
    await until(lambda: a.get_combat_state() == b.get_combat_state() == state.IDLE, 'recovery')
    await place(gap=90)
    before = b.get_health()
    await hit('I')
    sample = snapshot()
    assert sample['health'][1] == max(0, before-heavy_kick)
ko = snapshot()
assert ko['health'] == [1000, 0] and ko['score'] == [1, 0] and ko['message'] == 'Fighter A wins'
assert mode.reset_round()
reset = snapshot()
assert mode.get_fight_hud() == hud and reset['health'] == [1000, 1000]
assert reset['time'] == 99 and reset['message'] == '3' and reset['cue'] == ''
{'world': world.get_path_name(), 'initial_hud': starting, 'combo_hud': combo,
 'ko_hud': ko, 'reset_hud': reset, 'same_widget': True, 'screenshot': relative}

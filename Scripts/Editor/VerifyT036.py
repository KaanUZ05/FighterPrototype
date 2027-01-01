# Confirm all four loaded definitions in one local PIE match.
import csv
from pathlib import Path

gs = unreal.GameplayStatics
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
mode = gs.get_game_mode(world)
pc = gs.get_player_controller(world, 0)
fighters = [gs.get_player_pawn(world, slot) for slot in (0, 1)]
a, b = fighters
root = Path(unreal.Paths.project_dir()).resolve()
with (root / 'data/special_moves.csv').open(encoding='utf-8', newline='') as seed:
    rows = list(csv.DictReader(seed))
state = unreal.FightCombatState

def command(text):
    unreal.SystemLibrary.execute_console_command(world, text, pc)

async def until(check, label):
    for _ in range(1500):
        if check():
            return
        await asyncio.sleep(0)
    raise AssertionError((label, mode.get_combat_frame(), [f.get_combat_state() for f in fighters]))

async def shot(name):
    path = Path(probe_output_dir) / f'T036-{name}-PIE.png'
    before = path.stat().st_mtime_ns if path.exists() else None
    command(f'shot showui filename="{path.as_posix()}" -nosuffix')
    await until(lambda: path.exists() and path.stat().st_mtime_ns != before, f'{name} capture')
    return path.relative_to(root).as_posix() if path.is_relative_to(root) else path.as_posix()

async def trial(row, key, xs):
    await until(lambda: all(f.get_combat_state() == state.IDLE for f in fighters), 'neutral')
    caster_index = int(row['fighter'] == 'B')
    caster, defender = fighters[caster_index], fighters[1-caster_index]
    slot = int(row['slot']) - 1
    move = caster.get_editor_property('special_moves').get_editor_property('slots')[slot]
    for field in row.keys() - {'fighter', 'slot', 'move_id', 'behavior', 'attack_level'}:
        assert float(row[field]) == move.get_editor_property(field), (row['move_id'], field)
    assert str(move.move_id) == row['move_id']
    assert move.behavior == getattr(unreal.FightSpecialBehavior, row['behavior'])
    assert move.attack_level == getattr(unreal.FightAttackLevel, row['attack_level'])
    for fighter, x in zip(fighters, xs):
        fighter.set_actor_location(unreal.Vector(x, 0, fighter.get_actor_location().z), False, True)
    frame = mode.get_combat_frame()
    await until(lambda: mode.get_combat_frame() >= frame + 2, 'facing')
    before = defender.get_health()
    instance = caster.get_last_special_instance_id() + 1
    command(f'Fight.TestViewportInput {key} press')
    await until(lambda: caster.get_last_special_instance_id() == instance, row['move_id'] + ' input')
    command(f'Fight.TestViewportInput {key} release')
    assert caster.get_last_special_slot() == slot
    assert caster.get_last_normal_instance_id() == 0
    start = caster.get_last_special_start_frame()
    assert caster.get_special_cooldown_frames(slot, start) == move.cooldown_frames
    if row['behavior'] == 'PROJECTILE':
        await until(lambda: mode.get_active_projectile_count() == 1, 'bolt in flight')
        launch = mode.get_combat_frame()
        await until(lambda: mode.get_combat_frame() >= launch + 8, 'bolt fully clear of caster')
    else:
        await until(lambda: caster.get_combat_state() == state.SPECIAL_ACTIVE, 'active effect')
    screenshot = await shot(row['move_id'])
    await until(lambda: defender.get_health() == before - move.damage, row['move_id'] + ' hit')
    contact = defender.get_last_received_impact().contact
    assert str(contact.special_move) == row['move_id']
    if row['behavior'] != 'PROJECTILE':
        assert start + move.startup_frames <= contact.frame < start + move.startup_frames + move.active_frames
    await until(lambda: caster.get_combat_state() == state.IDLE, 'special recovery complete')
    assert mode.get_combat_frame() >= start + move.startup_frames + move.active_frames + move.recovery_frames
    return {'fighter': row['fighter'], 'slot': slot + 1, 'move': row['move_id'],
            'damage': move.damage, 'startup': move.startup_frames, 'active': move.active_frames,
            'recovery': move.recovery_frames, 'cooldown': move.cooldown_frames, 'screenshot': screenshot}

await until(lambda: mode.get_match_phase() == unreal.FightMatchPhase.FIGHTING, 'countdown')
fixtures = {
    'LungeStrike': ('O', (-90, 90)),
    'ArcPulse': ('P', (-45, 45)),
    'EnergyBolt': ('Gamepad_LeftShoulder', (-180, 200)),
    'DelayedSigil': ('Gamepad_RightTrigger', (24, 200))
}
results = []
for row in rows:
    key, xs = fixtures[row['move_id']]
    results.append(await trial(row, key, xs))
assert a.get_editor_property('shared_stats') == b.get_editor_property('shared_stats')
assert a.get_editor_property('shared_normals') == b.get_editor_property('shared_normals')
assert [a.get_health(), b.get_health()] == [830, 850]
{'world': world.get_path_name(), 'moves': results, 'shared_asset_identity': True,
 'loaded_values_match_csv': True, 'health_after': [a.get_health(), b.get_health()]}

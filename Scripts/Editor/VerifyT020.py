# Run through Unreal MCP execute_python in greybox PIE.
import csv
import json
from pathlib import Path

gs = unreal.GameplayStatics
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
mode = gs.get_game_mode(world)
pc = gs.get_player_controller(world, 0)
fighters = [gs.get_player_pawn(world, slot) for slot in (0, 1)]
a, b = fighters
state = unreal.FightCombatState
project = Path(unreal.Paths.project_dir())
rules = json.loads((project / 'data/combat_rules.json').read_text(encoding='utf-8'))
with (project / 'data/shared_normals.csv').open(encoding='utf-8', newline='') as stream:
    rows = {row['Input']: row for row in csv.DictReader(stream)}

def check(scope, field, actual, expected):
    assert actual == expected, f'{scope} {field}: got {actual}, expected {expected}'

stats = a.get_editor_property('shared_stats')
normals = a.get_editor_property('shared_normals')
check('fighters', 'shared stats object', stats, b.get_editor_property('shared_stats'))
check('fighters', 'shared normals object', normals, b.get_editor_property('shared_normals'))
check('fighters', 'starting HP', [f.get_health() for f in fighters], [rules['max_health']] * 2)
stats_fields = {'forward_walk_cm_s': 'forward_walk_speed', 'backward_walk_cm_s': 'backward_walk_speed',
                'max_horizontal_acceleration_cm_s2': 'ground_acceleration', 'jump_apex_height_cm': 'jump_apex',
                'gravity_scale': 'gravity_scale', 'pushbox_capsule_radius_cm': 'capsule_radius',
                'pushbox_capsule_halfheight_cm': 'standing_half_height',
                'crouching_capsule_halfheight_cm': 'crouching_half_height', 'input_buffer_frames': 'input_buffer_frames'}
for key, prop in stats_fields.items():
    check('shared stats', prop, stats.get_editor_property(prop), rules['shared_base_stats'][key])

moves = {str(move.input_label): move for move in normals.get_editor_property('moves')}
check('shared normals', 'move labels', sorted(moves), sorted(rows))
fields = {'StartupFrames': 'startup_frames', 'ActiveFrames': 'active_frames', 'RecoveryFrames': 'recovery_frames',
          'Damage': 'damage', 'HitstunFrames': 'hitstun_frames', 'BlockstunFrames': 'blockstun_frames',
          'RangeCm': 'range_cm', 'HitboxWidthCm': 'hitbox_width_cm', 'HitboxHeightCm': 'hitbox_height_cm'}
for label, move in moves.items():
    for column, prop in fields.items():
        check(label, column, move.get_editor_property(prop), float(rows[label][column]))
    check(label, 'attack level', move.attack_level, getattr(unreal.FightAttackLevel, rows[label]['AttackLevel'].upper()))
    check(label, 'stance', move.stance, getattr(unreal.FightNormalStance, rows[label]['Stance'].upper()))

bindings = {'LP': ('J', 'Gamepad_FaceButton_Left'), 'HP': ('K', 'Gamepad_FaceButton_Top'),
            'LK': ('U', 'Gamepad_FaceButton_Right'), 'HK': ('I', 'Gamepad_RightShoulder')}

def send(key, event):
    unreal.SystemLibrary.execute_console_command(world, f'Fight.TestViewportInput {key} {event}', pc)

async def wait_for(test, scope):
    for _ in range(600):
        if test():
            return
        await asyncio.sleep(0)
    raise AssertionError(f'{scope}: timed out at frame {mode.get_combat_frame()} '
                         f'with states {[f.get_combat_state() for f in fighters]}')

async def trial(label, slot, facing, within_range):
    attacker, defender = fighters[slot], fighters[1 - slot]
    scope = f"{label} slot={slot + 1} facing={facing:+} {'hit' if within_range else 'whiff'}"
    move = moves[label]
    lengths = (move.startup_frames, move.active_frames, move.recovery_frames)
    threshold = move.range_cm + stats.get_editor_property('capsule_radius')
    gap = threshold + (-1 if within_range else 1)
    for fighter, x in ((attacker, -gap * facing / 2), (defender, gap * facing / 2)):
        fighter.set_actor_location(unreal.Vector(x, 0, fighter.get_actor_location().z), False, True)
    before_frame = mode.get_combat_frame()
    await wait_for(lambda: mode.get_combat_frame() >= before_frame + 2, scope + ' facing')
    hp_before = defender.get_health()
    contacts_before = attacker.get_contact_count()
    instance_before = attacker.get_last_normal_instance_id()
    key = bindings[label][slot]
    send(key, 'press')
    await wait_for(lambda: attacker.get_last_normal_instance_id() > instance_before, scope + ' input')
    send(key, 'release')
    check(scope, 'move', attacker.get_last_normal(), move.move)
    first = attacker.get_last_normal_start_frame()
    phase_samples = set()
    while mode.get_combat_frame() < first + sum(lengths):
        elapsed = mode.get_combat_frame() - first
        if elapsed < lengths[0]:
            expected, phase_frame = state.NORMAL_STARTUP, elapsed
        elif elapsed < sum(lengths[:2]):
            expected, phase_frame = state.NORMAL_ACTIVE, elapsed - lengths[0]
        else:
            expected, phase_frame = state.NORMAL_RECOVERY, elapsed - sum(lengths[:2])
        check(scope, f'state at move frame {elapsed}', attacker.get_combat_state(), expected)
        check(scope, f'phase counter at move frame {elapsed}', attacker.get_normal_phase_frame(), phase_frame)
        phase_samples.add(expected)
        await asyncio.sleep(0)
    check(scope, 'observed all phases', len(phase_samples), 3)
    check(scope, 'attacker after recovery', attacker.get_combat_state(), state.IDLE)
    check(scope, 'single activation', attacker.get_last_normal_instance_id(), instance_before + 1)
    expected_damage = move.damage if within_range else 0
    check(scope, 'damage once', hp_before - defender.get_health(), expected_damage)
    check(scope, 'contact count', attacker.get_contact_count() - contacts_before, int(within_range))
    result = {'range_edge_cm': threshold, 'tested_gap_cm': gap, 'frames': lengths, 'damage': expected_damage}
    if within_range:
        impact = defender.get_last_received_impact()
        check(scope, 'contact facing', impact.contact.direction, facing)
        check(scope, 'contact frame offset', impact.contact.frame - first, lengths[0])
        check(scope, 'hitstun', impact.hitstun_frames, move.hitstun_frames)
        check(scope, 'hitstop', impact.hitstop_frames, normals.get_editor_property('hitstop_frames'))
        check(scope, 'knockback toward facing', round(facing * impact.knockback_x, 3), normals.get_editor_property('knockback_cm'))
        result.update(contact_frame_offset=impact.contact.frame - first, stun=impact.hitstun_frames,
                      hitstop=impact.hitstop_frames, knockback_cm=facing * impact.knockback_x)
    await wait_for(lambda: defender.get_combat_state() == state.IDLE, scope + ' defender recovery')
    return result

matrix = {}
for label in bindings:
    cases = []
    baseline = None
    for slot, facing in ((0, 1), (1, -1), (0, -1), (1, 1)):
        result = {'hit': await trial(label, slot, facing, True), 'whiff': await trial(label, slot, facing, False)}
        if baseline is None:
            baseline = result
        check(f'{label} slot={slot + 1} facing={facing:+}', 'mirrored result', result, baseline)
        cases.append({'slot': slot + 1, 'facing': facing, **result})
    matrix[label] = cases
{'world': world.get_path_name(), 'scenario_count': 32, 'shared_stats_verified': list(stats_fields.values()),
 'matrix': matrix, 'health_after': [f.get_health() for f in fighters]}

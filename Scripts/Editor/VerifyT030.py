# Run a scripted best-of-three through the live greybox viewport.
from pathlib import Path

gs = unreal.GameplayStatics
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
mode = gs.get_game_mode(world)
controllers = [gs.get_player_controller(world, slot) for slot in (0, 1)]
fighters = [gs.get_player_pawn(world, slot) for slot in (0, 1)]
a, b = fighters
camera = controllers[0].get_view_target()
hud = mode.get_fight_hud()
phase = unreal.FightMatchPhase
state = unreal.FightCombatState
reason = unreal.FightRoundEnd


def command(text):
    unreal.SystemLibrary.execute_console_command(world, text, controllers[0])


def send(key, event):
    command(f'Fight.TestViewportInput {key} {event}')


def tap(key):
    send(key, 'press')
    send(key, 'release')


async def until(check, label):
    for _ in range(1800):
        if check():
            return
        await asyncio.sleep(0)
    raise AssertionError((label, mode.get_match_phase(), mode.get_combat_frame(),
                          [f.get_combat_state() for f in fighters]))


def snapshot():
    health = [hud.get_displayed_health(slot) for slot in (0, 1)]
    clock = hud.get_displayed_seconds()
    score = [int(field) for field in hud.get_displayed_score().split('\u2013')]
    assert health == [f.get_health() for f in fighters]
    assert clock == (mode.get_round_frames_remaining() + 59) // 60
    assert score == [mode.get_round_wins(slot) for slot in (0, 1)]
    return {'round': mode.get_round_number(), 'health': health, 'seconds': clock,
            'score': score, 'message': hud.get_displayed_message(),
            'cue': hud.get_displayed_cue()}


async def place(x_a, x_b):
    for fighter, x in zip(fighters, (x_a, x_b)):
        fighter.set_actor_location(unreal.Vector(x, 0, fighter.get_actor_location().z), False, True)
    target = mode.get_combat_frame() + 2
    await until(lambda: mode.get_combat_frame() >= target, 'fighters face each other')


async def neutral():
    await until(lambda: all(f.get_combat_state() == state.IDLE for f in fighters), 'recovery')


async def contact(attacker, key):
    instance = attacker.get_last_normal_instance_id() + 1
    send(key, 'press')
    await until(lambda: attacker.get_last_normal_instance_id() == instance, key + ' startup')
    send(key, 'release')
    await until(lambda: attacker.get_last_contact().instance_id == instance, key + ' contact')
    return attacker.get_last_contact()


async def block(defender, attacker, keys, guard, attack):
    for key in keys:
        send(key, 'press')
    await until(lambda: defender.get_guard() == guard, 'hold back to guard')
    assert (await contact(attacker, attack)).blocked
    impact = defender.get_last_received_impact()
    assert defender.get_combat_state() == state.BLOCKSTUN and impact.damage == 0
    result = snapshot()
    assert result['health'] == [1000, 1000] and result['cue'] == 'BLOCK'
    for key in keys:
        send(key, 'release')
    await neutral()
    result['blockstun_frames'] = impact.blockstun_frames
    return result


async def timeout(expected_round, expected_score):
    command('Fight.TestRoundFrames 3')
    await until(mode.is_round_ended, 'timeout')
    assert mode.get_round_end_reason() == reason.TIMEOUT
    result = snapshot()
    assert result['round'] == expected_round and result['score'] == expected_score
    assert result['seconds'] == 0
    return result


async def begin_round():
    await until(lambda: mode.get_match_phase() == phase.FIGHTING, 'countdown')
    result = snapshot()
    assert result['health'] == [1000, 1000] and result['seconds'] == 99 and result['cue'] == ''
    return result


async def capture_result():
    project = Path(unreal.Paths.project_dir()).resolve()
    path = Path(probe_output_dir) / 'T030-Result-PIE.png'
    previous = path.stat().st_mtime_ns if path.exists() else None
    await asyncio.sleep(0.25)
    command(f'shot showui filename="{path.as_posix()}" -nosuffix')
    for _ in range(60):
        if path.exists() and path.stat().st_mtime_ns != previous:
            return path.relative_to(project).as_posix() if path.is_relative_to(project) else path.as_posix()
        await asyncio.sleep(0.035)
    raise AssertionError(f'No new screenshot {path}')


assert hud.is_in_viewport() and await begin_round()
await place(-720, -635)
left_guard = await block(a, b, ('A',), unreal.FightGuard.STANDING, 'Gamepad_FaceButton_Left')
await place(635, 720)
right_guard = await block(b, a, ('Gamepad_DPad_Right', 'Gamepad_DPad_Down'),
                          unreal.FightGuard.CROUCHING, 'K')

await place(-39, 39)
combos = []
for key in ('J', 'U', 'K'):
    combos.append((await contact(a, key)).combo_hits)
combo = snapshot()
assert combos == [1, 2, 3] and combo['health'] == [1000, 870] and combo['cue'] == '3 HIT COMBO'
first_win = await timeout(1, [1, 0])

await until(lambda: mode.get_match_phase() == phase.COUNTDOWN, 'round two countdown')
tap('Escape')
assert mode.is_match_paused() and hud.get_displayed_menu_title() == 'Paused'
frozen = (mode.get_combat_frame(), mode.get_countdown_frames_remaining(),
          mode.get_round_frames_remaining())
await asyncio.sleep(0.2)
assert frozen == (mode.get_combat_frame(), mode.get_countdown_frames_remaining(),
                  mode.get_round_frames_remaining())
tap('Escape')
assert not mode.is_match_paused() and hud.get_displayed_menu_title() == ''
assert (await begin_round())['round'] == 2
draw = await timeout(2, [1, 0])
assert draw['message'] == 'Draw' and draw['health'] == [1000, 1000]
replay = await begin_round()
assert replay['round'] == 2 and replay['score'] == [1, 0]

await place(-44, 44)
await contact(b, 'Gamepad_FaceButton_Top')
assert snapshot()['health'] == [935, 1000]
second_win = await timeout(2, [1, 1])

assert (await begin_round())['round'] == 3
moves = a.get_editor_property('shared_normals').get_editor_property('moves')
kick_damage = next(move.damage for move in moves if str(move.input_label) == 'HK')
ko_damage = []
while not mode.is_round_ended():
    await neutral()
    await place(-45, 45)
    before = b.get_health()
    assert not (await contact(a, 'I')).blocked
    assert b.get_health() == max(0, before-kick_damage)
    ko_damage.append(before-b.get_health())
assert mode.get_round_end_reason() == reason.KO and mode.get_round_ko_count() == 1
assert mode.get_match_phase() == phase.MATCH_OVER and not mode.reset_round()
final = snapshot()
assert final['score'] == [2, 1] and final['health'] == [1000, 0]
assert hud.get_displayed_menu_title() == 'Fighter A wins the match'
screenshot = await capture_result()

hud.get_menu_action_button().get_editor_property('on_clicked').broadcast()
assert mode.get_match_phase() == phase.COUNTDOWN
rematch = snapshot()
assert rematch['round'] == 1 and rematch['score'] == [0, 0]
assert rematch['health'] == [1000, 1000] and rematch['seconds'] == 99 and rematch['cue'] == ''
assert mode.get_round_ko_count() == 0 and mode.get_hitstop_remaining() == 0
assert all(f.get_last_normal_instance_id() == f.get_contact_count() == 0 for f in fighters)
assert all(c.get_view_target() == camera for c in controllers)
assert [gs.get_player_pawn(world, slot) for slot in (0, 1)] == fighters
assert mode.get_fight_hud() == hud
await begin_round()
{'world': world.get_path_name(), 'guards': {'left_standing': left_guard, 'right_crouching': right_guard},
 'combo_hits': combos, 'combo': combo, 'first_timeout_win': first_win, 'draw': draw, 'replay': replay,
 'second_timeout_win': second_win, 'final_ko': final, 'ko_damage': ko_damage,
 'countdown_pause_frozen': True, 'rematch': rematch, 'same_pawns_camera_and_hud': True,
 'screenshot': screenshot}

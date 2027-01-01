# Exercise the real Enhanced Input mappings in a clean greybox PIE session.
gs = unreal.GameplayStatics
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
mode = gs.get_game_mode(world)
pc = gs.get_player_controller(world, 0)
a, b = [gs.get_player_pawn(world, i) for i in (0, 1)]
hud = mode.get_fight_hud()
state = unreal.FightCombatState

def send(key, edge):
    unreal.SystemLibrary.execute_console_command(world, f'Fight.TestViewportInput {key} {edge}', pc)

async def until(predicate, label):
    for _ in range(1200):
        if predicate():
            return
        await asyncio.sleep(0)
    raise AssertionError((label, mode.get_combat_frame(), [a.get_combat_input_debug(), b.get_combat_input_debug()]))

async def frames(count):
    target = mode.get_combat_frame() + count
    await until(lambda: mode.get_combat_frame() >= target, 'frame advance')

def ready(fighter, slot):
    return fighter.get_special_cooldown_frames(slot, mode.get_combat_frame()) == 0

await until(lambda: mode.get_match_phase() == unreal.FightMatchPhase.FIGHTING, 'countdown')
send('O', 'press')
send('J', 'press')
send('Gamepad_LeftShoulder', 'press')
await until(lambda: a.get_last_special_instance_id() == b.get_last_special_instance_id() == 1, 'special 1')
send('J', 'release')
send('Gamepad_LeftShoulder', 'release')
assert a.get_last_special_slot() == b.get_last_special_slot() == 0
assert a.get_last_normal_instance_id() == b.get_last_normal_instance_id() == 0
assert a.get_combat_state() == b.get_combat_state() == state.SPECIAL_STARTUP
await until(lambda: a.get_combat_state() == state.SPECIAL_ACTIVE, 'lunge active')
active_frame = mode.get_combat_frame() - a.get_last_special_start_frame()
assert 14 <= active_frame < 20
await until(lambda: a.get_combat_state() == state.SPECIAL_RECOVERY, 'lunge recovery')
assert 20 <= mode.get_combat_frame() - a.get_last_special_start_frame() < 44
assert 'S1' in hud.get_displayed_special_cooldown(0)
await until(lambda: a.get_combat_state() == b.get_combat_state() == state.IDLE, 'both recovered')

send('Gamepad_LeftShoulder', 'press')
await frames(8)
send('Gamepad_LeftShoulder', 'release')
assert b.get_last_special_instance_id() == 1 and not ready(b, 0)
send('P', 'press')
send('Gamepad_RightTrigger', 'press')
await until(lambda: a.get_last_special_instance_id() == b.get_last_special_instance_id() == 2, 'special 2')
send('P', 'release')
send('Gamepad_RightTrigger', 'release')
assert a.get_last_special_slot() == b.get_last_special_slot() == 1
await until(lambda: b.get_combat_state() == state.SPECIAL_ACTIVE, 'sigil active')
assert 36 <= mode.get_combat_frame() - b.get_last_special_start_frame() < 44
await until(lambda: ready(a, 0) and ready(b, 0), 'first cooldowns expire')
await frames(10)
assert a.get_last_special_instance_id() == b.get_last_special_instance_id() == 2
assert a.get_last_normal_instance_id() == b.get_last_normal_instance_id() == 0
send('O', 'release')
await frames(3)
send('O', 'press')
await until(lambda: a.get_last_special_instance_id() == 3, 'fresh press after cooldown')
send('O', 'release')
{'world': world.get_path_name(), 'slot_instances': [3, 2], 'selected_slots': [[0, 1], [0, 1]],
 'priority_over_same_frame_normal': True, 'held_press_did_not_repeat': True,
 'independent_cooldowns': True, 'cooldown_visible': True,
 'startup_active_recovery_verified': True}

# Run through Unreal MCP execute_python in greybox PIE.
gs = unreal.GameplayStatics
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
mode = gs.get_game_mode(world)
pc = gs.get_player_controller(world, 0)
fighters = [gs.get_player_pawn(world, index) for index in (0, 1)]
a, b = fighters
stats = a.get_editor_property('shared_stats')
normals = a.get_editor_property('shared_normals')
assert stats == b.get_editor_property('shared_stats') and normals == b.get_editor_property('shared_normals')
lp = next(move for move in normals.get_editor_property('moves') if str(move.input_label) == 'LP')
threshold = lp.range_cm + stats.get_editor_property('capsule_radius')

def send(key, event):
    unreal.SystemLibrary.execute_console_command(world, f'Fight.TestViewportInput {key} {event}', pc)

async def wait_for(test):
    for _ in range(500):
        if test():
            return
        await asyncio.sleep(0)
    raise AssertionError([(fighter.get_combat_state(), fighter.get_combat_input_debug()) for fighter in fighters])

async def run(slot, facing, gap, expected):
    attacker, defender = fighters[slot], fighters[1 - slot]
    for fighter, x in ((attacker, -facing * gap / 2), (defender, facing * gap / 2)):
        fighter.set_actor_location(unreal.Vector(x, 0, fighter.get_actor_location().z), False, True)
    before = attacker.get_contact_count()
    previous = attacker.get_last_normal_instance_id()
    key = ('J', 'Gamepad_FaceButton_Left')[slot]
    frame = mode.get_combat_frame()
    await wait_for(lambda: mode.get_combat_frame() >= frame + 2)
    send(key, 'press')
    await wait_for(lambda: attacker.get_last_normal_instance_id() == previous + 1)
    send(key, 'release')
    await wait_for(lambda: attacker.get_combat_state() == unreal.FightCombatState.IDLE)
    delta = attacker.get_contact_count() - before
    assert delta == expected, (slot, facing, gap, delta)
    contact = attacker.get_last_contact()
    if expected:
        assert contact.direction == facing and contact.instance_id == previous + 1
        assert contact.frame - attacker.get_last_normal_start_frame() == lp.startup_frames
    return {'slot': slot, 'facing': facing, 'center_gap_cm': gap, 'contacts': delta}

checks = []
for slot, facing in ((0, 1), (1, -1), (0, -1), (1, 1)):
    checks.append(await run(slot, facing, threshold - 1, 1))
    checks.append(await run(slot, facing, threshold + 1, 0))
health = [fighter.get_editor_property('health') for fighter in fighters]
assert health == [1000, 1000]
{'world': world.get_path_name(), 'LP_threshold_cm': threshold, 'checks': checks, 'health': health}

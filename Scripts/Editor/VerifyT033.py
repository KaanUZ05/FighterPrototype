# Exercise projectile resolution and cleanup in the live greybox.
gs = unreal.GameplayStatics
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
mode = gs.get_game_mode(world)
pc = gs.get_player_controller(world, 0)
a, b = [gs.get_player_pawn(world, slot) for slot in (0, 1)]
move = b.get_editor_property('special_moves').get_editor_property('slots')[0]

def command(text):
    unreal.SystemLibrary.execute_console_command(world, text, pc)

async def until(check, label):
    for _ in range(1500):
        if check():
            return
        await asyncio.sleep(0)
    raise AssertionError((label, mode.get_combat_frame(), a.get_health(), mode.get_active_projectile_count()))

async def frames(count):
    target = mode.get_combat_frame() + count
    await until(lambda: mode.get_combat_frame() >= target, 'frame advance')

async def place(x_a, x_b):
    for fighter, x in ((a, x_a), (b, x_b)):
        fighter.set_actor_location(unreal.Vector(x, 0, fighter.get_actor_location().z), False, True)
    await frames(2)

async def launch():
    instance = b.get_last_special_instance_id() + 1
    await until(lambda: b.get_special_cooldown_frames(0, mode.get_combat_frame()) == 0, 'bolt ready')
    command('Fight.TestViewportInput Gamepad_LeftShoulder press')
    await until(lambda: b.get_last_special_instance_id() == instance, 'bolt startup')
    command('Fight.TestViewportInput Gamepad_LeftShoulder release')
    assert mode.get_active_projectile_count() == 0
    await until(lambda: mode.get_active_projectile_count() == 1, 'projectile spawned')
    return gs.get_all_actors_of_class(world, unreal.FightProjectile)[0]

async def check_travel(projectile, sign):
    before = projectile.get_actor_location()
    await frames(4)
    after = projectile.get_actor_location()
    assert before.y == after.y == 0 and before.z == after.z
    assert (after.x - before.x) * sign >= 4 * move.travel_speed / 60 - 0.01
    return after.x - before.x

await until(lambda: mode.get_match_phase() == unreal.FightMatchPhase.FIGHTING, 'countdown')
await place(-250, 250)
left_travel = await check_travel(await launch(), -1)
await until(lambda: a.get_health() == 1000 - move.damage, 'left bolt hit')
impact = a.get_last_received_impact()
assert str(impact.contact.special_move) == 'EnergyBolt' and not impact.contact.blocked
assert mode.get_active_projectile_count() == 0
await frames(20)
assert a.get_health() == 1000 - move.damage and b.get_health() == 1000

await place(720, 435)
command('Fight.TestViewportInput D press')
right_travel = await check_travel(await launch(), 1)
await until(lambda: a.get_combat_state() == unreal.FightCombatState.BLOCKSTUN, 'right bolt blocked')
assert a.get_health() == 1000 - move.damage and mode.get_active_projectile_count() == 0
blocked = a.get_last_received_impact()
assert blocked.contact.blocked and blocked.damage == 0 and str(blocked.contact.special_move) == 'EnergyBolt'
command('Fight.TestViewportInput D release')
await until(lambda: a.get_combat_state() == unreal.FightCombatState.IDLE, 'guard recovered')

await place(-550, 0)
await launch()
boundary_start = b.get_last_special_start_frame() + move.startup_frames
await place(500, 0)
await until(lambda: mode.get_active_projectile_count() == 0, 'left stage boundary')
boundary_time = mode.get_combat_frame() - boundary_start
assert 65 < boundary_time < move.lifetime_frames

await place(-700, 700)
await launch()
lifetime_start = b.get_last_special_start_frame() + move.startup_frames
await until(lambda: mode.get_active_projectile_count() == 0, 'lifetime expiry')
assert move.lifetime_frames <= mode.get_combat_frame() - lifetime_start <= move.lifetime_frames + 8
assert a.get_health() == 1000 - move.damage and b.get_health() == 1000

await place(-550, 0)
await launch()
command('Fight.TestRoundFrames 3')
await until(mode.is_round_ended, 'round ends with bolt in flight')
assert mode.get_active_projectile_count() == 0 and mode.reset_round()
assert mode.get_active_projectile_count() == 0 and [a.get_health(), b.get_health()] == [1000, 1000]
{'world': world.get_path_name(), 'left_dx_cm': left_travel, 'right_dx_cm': right_travel,
 'collision_damage': impact.damage, 'blocked_damage': blocked.damage,
 'owner_untouched': True, 'one_hit_per_bolt': True, 'boundary_frames': boundary_time,
 'lifespan_frames': move.lifetime_frames, 'round_cleanup': True}

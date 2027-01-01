# Exercise bounded lunge travel and the same post-skill movement on each side.
gs = unreal.GameplayStatics
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
mode = gs.get_game_mode(world)
pc = gs.get_player_controller(world, 0)
a, b = [gs.get_player_pawn(world, slot) for slot in (0, 1)]
move = a.get_editor_property('special_moves').get_editor_property('slots')[0]
state = unreal.FightCombatState
ground_z = a.get_actor_location().z

def send(key, edge):
    unreal.SystemLibrary.execute_console_command(world, f'Fight.TestViewportInput {key} {edge}', pc)

async def until(check, label):
    for _ in range(1500):
        if check():
            return
        await asyncio.sleep(0)
    raise AssertionError((label, mode.get_combat_frame(), a.get_combat_state(),
                          a.get_actor_location(), b.get_actor_location()))

async def frames(count):
    target = mode.get_combat_frame() + count
    await until(lambda: mode.get_combat_frame() >= target, 'frame advance')

async def place(x_a, x_b, lift=0):
    for fighter, x, z in ((a, x_a, ground_z), (b, x_b, ground_z + lift)):
        fighter.set_actor_location(unreal.Vector(x, 0, z), False, True)
    await frames(4)

async def ready():
    await until(lambda: a.get_combat_state() == state.IDLE and
                a.get_special_cooldown_frames(0, mode.get_combat_frame()) == 0, 'lunge ready')

async def start():
    instance = a.get_last_special_instance_id() + 1
    send('O', 'press')
    await until(lambda: a.get_last_special_instance_id() == instance, 'lunge startup')
    send('O', 'release')
    assert a.get_combat_state() == state.SPECIAL_STARTUP

async def measure():
    origin = a.get_actor_location()
    await start()
    assert abs(a.get_actor_location().x - origin.x) < 0.1
    await until(lambda: a.get_combat_state() == state.SPECIAL_RECOVERY, 'lunge recovery')
    recovery_frame = mode.get_combat_frame() - a.get_last_special_start_frame()
    assert move.startup_frames + move.active_frames <= recovery_frame < move.startup_frames + move.active_frames + move.recovery_frames
    finish = a.get_actor_location()
    await until(lambda: a.get_combat_state() == state.IDLE, 'lunge complete')
    assert abs(a.get_actor_location().x - finish.x) < 0.1 and abs(finish.y) < 0.01
    return finish.x - origin.x

await until(lambda: mode.get_match_phase() == unreal.FightMatchPhase.FIGHTING, 'countdown')
free = []
for sign in (1, -1):
    await ready()
    await place(-220 * sign, 220 * sign)
    free.append(await measure())
    assert abs(free[-1] - sign * (move.travel_speed * move.active_frames / 60)) < 0.25
assert [a.get_health(), b.get_health()] == [1000, 1000]

await ready()
await place(-120, 0)
body_stop = await measure()
assert 0 < body_stop < move.travel_speed * move.active_frames / 60
assert b.get_actor_location().x - a.get_actor_location().x >= 75
impact = b.get_last_received_impact()
assert str(impact.contact.special_move) == 'LungeStrike' and impact.damage == move.damage
assert b.get_health() == 1000 - move.damage

walls = []
for sign in (1, -1):
    await ready()
    await place(670 * sign, 720 * sign, lift=350)
    await measure()
    walls.append(a.get_actor_location().x)
    assert abs(walls[-1] - 722 * sign) < 0.4

await ready()
await place(-43, 43)
before = a.get_actor_location().x
send('O', 'press')
send('Gamepad_FaceButton_Left', 'press')
await until(lambda: a.get_combat_state() == state.SPECIAL_STARTUP, 'interrupted lunge startup')
send('O', 'release')
send('Gamepad_FaceButton_Left', 'release')
await until(lambda: a.get_combat_state() == state.HITSTUN, 'normal interrupts lunge')
await until(lambda: a.get_combat_state() == b.get_combat_state() == state.IDLE, 'reaction ends')
assert a.get_actor_location().x < before and b.get_health() == 1000 - move.damage

await place(-220, 220)
send('D', 'press')
send('Gamepad_DPad_Left', 'press')
await frames(22)
send('D', 'release')
send('Gamepad_DPad_Left', 'release')
walk = [a.get_actor_location().x + 220, 220 - b.get_actor_location().x]
assert min(walk) > 25 and abs(walk[0] - walk[1]) < 5
assert a.get_editor_property('shared_stats') == b.get_editor_property('shared_stats')
{'world': world.get_path_name(), 'free_lunge_dx_cm': free, 'body_lunge_dx_cm': body_stop,
 'wall_centers_cm': walls, 'damage': impact.damage, 'startup_interrupt': True,
 'post_skill_walk_dx_cm': walk, 'one_contact': True}

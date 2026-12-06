# Run through Unreal MCP execute_python in greybox PIE with both local players.
gs = unreal.GameplayStatics
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
controllers = [gs.get_player_controller(world, slot) for slot in (0, 1)]
a, b = fighters = [gs.get_player_pawn(world, slot) for slot in (0, 1)]
assert a and b and a != b
stats = a.get_editor_property('shared_stats')
assert stats and stats == b.get_editor_property('shared_stats')
assert stats.get_path_name() == '/Game/Fight/Core/DA_SharedFighterStats.DA_SharedFighterStats'
health = [fighter.get_editor_property('health') for fighter in fighters]
assert health == [stats.get_editor_property('max_health')] * 2
movements = [fighter.get_component_by_class(unreal.CharacterMovementComponent) for fighter in fighters]
capsules = [fighter.get_component_by_class(unreal.CapsuleComponent) for fighter in fighters]
assert movements[0].gravity_scale == movements[1].gravity_scale == stats.get_editor_property('gravity_scale')
assert movements[0].max_acceleration == movements[1].max_acceleration == stats.get_editor_property('ground_acceleration')
assert all(capsule.get_unscaled_capsule_radius() == stats.get_editor_property('capsule_radius') for capsule in capsules)

def send(names, event):
    for name in names:
        unreal.SystemLibrary.execute_console_command(world, f'Fight.TestViewportInput {name} {event}', controllers[0])

def positions():
    return [fighter.get_actor_location() for fighter in fighters]

def half_heights():
    return [capsule.get_unscaled_capsule_half_height() for capsule in capsules]

max_abs_y = 0.0
def snapshot():
    global max_abs_y
    points = positions()
    max_abs_y = max(max_abs_y, *(abs(point.y) for point in points))
    return points

async def walk(keys, property_name):
    start = snapshot()
    send(keys, 'press')
    await asyncio.sleep(0.44)
    end = snapshot()
    speed = [abs(fighter.get_velocity().x) for fighter in fighters]
    send(keys, 'release')
    await asyncio.sleep(0.24)
    aim = stats.get_editor_property(property_name)
    assert all(abs(value - aim) < 1.0 for value in speed), (property_name, speed, aim)
    dx = [point.x - origin.x for point, origin in zip(end, start)]
    assert abs(dx[0] + dx[1]) < 2.0 and min(abs(dx[0]), abs(dx[1])) > 50, dx
    return {'speed_cm_per_s': speed, 'dx_cm': dx}

forward = ('D', 'Gamepad_DPad_Left')
backward = ('A', 'Gamepad_DPad_Right')
jump = ('W', 'Gamepad_FaceButton_Bottom')
crouch = ('S', 'Gamepad_DPad_Down')
forward_result = await walk(forward, 'forward_walk_speed')
backward_result = await walk(backward, 'backward_walk_speed')
assert forward_result['dx_cm'][0] > 0 and backward_result['dx_cm'][0] < 0

stand = stats.get_editor_property('standing_half_height')
short = stats.get_editor_property('crouching_half_height')
walk_origin = snapshot()
send(crouch, 'press')
await asyncio.sleep(0.15)
assert half_heights() == [short, short]
send(forward, 'press')
send(jump, 'press')
await asyncio.sleep(0.22)
while_crouched = snapshot()
assert all(abs(point.x - origin.x) < 0.5 and abs(point.z - origin.z + stand - short) < 1
           for point, origin in zip(while_crouched, walk_origin)), (while_crouched, walk_origin)
send(jump, 'release')
send(forward, 'release')
send(crouch, 'release')
await asyncio.sleep(0.25)
assert half_heights() == [stand, stand]

ground = snapshot()
send(jump, 'press')
await asyncio.sleep(0.16)
send(crouch, 'press')
await asyncio.sleep(0.12)
assert half_heights() == [stand, stand]
send(crouch, 'release')
send(jump, 'release')
apexes = [0.0, 0.0]
for _ in range(35):
    for i, point in enumerate(snapshot()):
        apexes[i] = max(apexes[i], point.z - ground[i].z)
    await asyncio.sleep(0.028)
assert abs(apexes[0] - apexes[1]) < 1.0 and all(abs(z - stats.get_editor_property('jump_apex')) < 5 for z in apexes), apexes
for _ in range(15):
    landed = snapshot()
    if all(movement.is_moving_on_ground() for movement in movements):
        break
    await asyncio.sleep(0.05)
assert all(abs(point.z - start.z) < 1 for point, start in zip(landed, ground)), ([p.z for p in landed], [p.z for p in ground])

send(forward, 'press')
gaps = []
for _ in range(30):
    pair = snapshot()
    gaps.append(pair[1].x - pair[0].x)
    await asyncio.sleep(0.027)
send(forward, 'release')
assert 75.8 <= min(gaps) <= 77.5, min(gaps)
a.set_actor_location(unreal.Vector(-220, 0, 650), False, True)
b.set_actor_location(unreal.Vector(220, 0, 650), False, True)
a.launch_character(unreal.Vector(-3200, 2200, 550), True, True)
b.launch_character(unreal.Vector(3200, -2200, 550), True, True)
await asyncio.sleep(0.36)
walls = [point.x for point in snapshot()]
assert abs(walls[0] + 722) < 0.3 and abs(walls[1] - 722) < 0.3 and max_abs_y < 0.01, (walls, max_abs_y)
{'world': world.get_path_name(), 'shared_asset': stats.get_path_name(), 'health': health,
 'forward': forward_result, 'backward': backward_result, 'jump_apex_cm': apexes,
 'ground_only_stationary_crouch': True, 'minimum_pushbox_gap_cm': min(gaps), 'wall_centers_cm': walls,
 'max_abs_y_cm': max_abs_y}

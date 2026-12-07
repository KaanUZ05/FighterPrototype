# Run through Unreal MCP in a clean greybox PIE session.
gs = unreal.GameplayStatics
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
mode = gs.get_game_mode(world)
pc = gs.get_player_controller(world, 0)
fighters = [gs.get_player_pawn(world, i) for i in (0, 1)]
state = unreal.FightCombatState
asset = fighters[0].get_editor_property('shared_normals')
assert asset == fighters[1].get_editor_property('shared_normals')
moves = {str(m.input_label): m for m in asset.get_editor_property('moves')}
keys = {'LP': ('J', 'Gamepad_FaceButton_Left'), 'LK': ('U', 'Gamepad_FaceButton_Right'),
        'HP': ('K', 'Gamepad_FaceButton_Top')}

def send(key, event):
    unreal.SystemLibrary.execute_console_command(world, f'Fight.TestViewportInput {key} {event}', pc)

async def wait_for(check, label):
    for _ in range(800):
        if check():
            return
        await asyncio.sleep(0)
    raise AssertionError((label, mode.get_combat_frame(), [f.get_combat_state() for f in fighters]))

async def place(slot, facing, gap=78, wall=False):
    attacker, defender = fighters[slot], fighters[1-slot]
    target = facing * (720 if wall else gap / 2)
    for fighter, x in ((attacker, target - facing * gap), (defender, target)):
        fighter.set_actor_location(unreal.Vector(x, 0, fighter.get_actor_location().z), False, True)
    frame = mode.get_combat_frame()
    await wait_for(lambda: mode.get_combat_frame() >= frame + 2, 'facing')
    return attacker, defender

async def attack(slot, label):
    attacker = fighters[slot]
    instance = attacker.get_last_normal_instance_id()
    key = keys[label][slot]
    send(key, 'press')
    await wait_for(lambda: attacker.get_last_normal_instance_id() == instance + 1, label)
    send(key, 'release')
    assert attacker.get_last_normal() == moves[label].move
    return attacker.get_last_normal_start_frame(), instance + 1

async def settled():
    await wait_for(lambda: all(f.get_combat_state() == state.IDLE for f in fighters), 'both idle')

async def chain(slot, facing):
    a, b = await place(slot, facing)
    before = b.get_health()
    previous_contact = None
    hits = []
    offsets = []
    for index, label in enumerate(('LP', 'LK', 'HP'), 1):
        start, instance = await attack(slot, label)
        if previous_contact is not None:
            assert start - previous_contact == 1, (label, start, previous_contact)
            offsets.append(start-previous_contact)
        await wait_for(lambda: a.get_last_contact().instance_id == instance, label+' confirmed')
        impact = b.get_last_received_impact()
        assert not impact.contact.blocked and impact.contact.combo_hits == index
        assert impact.damage == moves[label].damage
        previous_contact = impact.contact.frame
        hits.append(impact.contact.combo_hits)
    await settled()
    return {'slot': slot, 'facing': facing, 'counts': hits, 'cancel_offsets': offsets, 'damage': before-b.get_health()}

rows = [await chain(slot, facing) for slot in (0, 1) for facing in (-1, 1)]
assert all(row['counts'] == [1, 2, 3] and row['damage'] == 130 for row in rows)

a, b = await place(0, 1)
start, instance = await attack(0, 'LP')
await wait_for(lambda: a.get_last_contact().instance_id == instance, 'late test hit')
impact_frame = a.get_last_contact().frame
await wait_for(lambda: mode.get_combat_frame() >= impact_frame + 5, 'expired cancel window')
send(keys['LK'][0], 'press')
await wait_for(lambda: 'LK+@' in a.get_combat_input_debug(), 'late command')
send(keys['LK'][0], 'release')
ready = start + moves['LP'].startup_frames + moves['LP'].active_frames + moves['LP'].recovery_frames
await wait_for(lambda: mode.get_combat_frame() >= ready, 'full recovery')
if a.get_last_normal_instance_id() > instance:
    assert a.get_last_normal_start_frame() >= ready
await settled()

a, b = await place(0, 1, gap=85, wall=True)
send('Gamepad_DPad_Right', 'press')
await wait_for(lambda: b.get_guard() == unreal.FightGuard.STANDING, 'standing guard')
_, instance = await attack(0, 'LP')
await wait_for(lambda: a.get_last_contact().instance_id == instance, 'blocked contact')
assert a.get_last_contact().blocked and a.get_last_contact().combo_hits == 0
send('Gamepad_DPad_Right', 'release')
send(keys['LK'][0], 'press')
await wait_for(lambda: 'LK+@' in a.get_combat_input_debug(), 'blocked command')
send(keys['LK'][0], 'release')
await settled()
assert a.get_last_normal_instance_id() == instance

a, b = await place(0, 1, gap=114)
_, instance = await attack(0, 'LP')
await wait_for(lambda: a.get_combat_state() == state.NORMAL_ACTIVE, 'whiff active')
send(keys['LK'][0], 'press')
await wait_for(lambda: 'LK+@' in a.get_combat_input_debug(), 'whiff command')
send(keys['LK'][0], 'release')
await settled()
assert a.get_last_normal_instance_id() == instance and a.get_last_contact().instance_id < instance

{'world': world.get_path_name(), 'chains': rows, 'late_cancel': False, 'blocked_cancel': False, 'whiff_cancel': False}

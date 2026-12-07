# Run through Unreal MCP in a clean greybox PIE session.
gs = unreal.GameplayStatics
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
mode = gs.get_game_mode(world)
pc = gs.get_player_controller(world, 0)
fighters = [gs.get_player_pawn(world, i) for i in (0, 1)]
phase = unreal.FightMatchPhase
reason = unreal.FightRoundEnd

def command(text):
    unreal.SystemLibrary.execute_console_command(world, text, pc)

async def until(check, name):
    for _ in range(1500):
        if check():
            return
        await asyncio.sleep(0)
    raise AssertionError((name, mode.get_match_phase(), mode.get_round_number(), mode.get_round_frames_remaining()))

def score():
    return [mode.get_round_wins(i) for i in (0, 1)]

async def pause_snapshot():
    assert gs.set_game_paused(world, True)
    before = [mode.get_combat_frame(), mode.get_countdown_frames_remaining(), mode.get_round_frames_remaining()]
    try:
        await asyncio.sleep(0.2)
        assert before == [mode.get_combat_frame(), mode.get_countdown_frames_remaining(), mode.get_round_frames_remaining()]
    finally:
        assert gs.set_game_paused(world, False)
    return before

await until(lambda: mode.get_match_phase() == phase.FIGHTING, 'opening countdown')
assert 0 < mode.get_round_frames_remaining() <= 5940
paused_round = await pause_snapshot()
command('Fight.TestRoundFrames 8')
await until(lambda: mode.get_match_phase() == phase.ROUND_OVER, 'equal HP draw')
assert mode.get_round_end_reason() == reason.TIMEOUT
assert str(mode.get_round_winner()) == 'None' and score() == [0, 0]
assert mode.get_round_number() == 1 and mode.get_round_frames_remaining() == 0
await until(lambda: mode.get_match_phase() == phase.COUNTDOWN, 'automatic draw replay')
assert mode.get_round_number() == 1 and mode.get_round_frames_remaining() == 5940
paused_countdown = await pause_snapshot()

async def win_on_hp(slot, expected):
    await until(lambda: mode.get_match_phase() == phase.FIGHTING, 'round starts')
    for i, fighter in enumerate(fighters):
        fighter.set_actor_location(unreal.Vector(-44 if i == 0 else 44, 0, fighter.get_actor_location().z), False, True)
    frame = mode.get_combat_frame()
    await until(lambda: mode.get_combat_frame() >= frame + 2, 'facing')
    key = ('K', 'Gamepad_FaceButton_Top')[slot]
    command(f'Fight.TestViewportInput {key} press')
    await until(lambda: fighters[slot].get_last_normal_instance_id() > 0, 'first move')
    command(f'Fight.TestViewportInput {key} release')
    await until(lambda: fighters[1-slot].get_health() == 935, 'HP lead')
    command('Fight.TestRoundFrames 3')
    await until(mode.is_round_ended, 'time adjudication')
    assert mode.get_round_end_reason() == reason.TIMEOUT and score() == expected
    assert str(mode.get_round_winner()) == ('FighterA', 'FighterB')[slot]
    return {'score': score(), 'winner': str(mode.get_round_winner()), 'round': mode.get_round_number()}

scores = [await win_on_hp(slot, expected) for slot, expected in ((0, [1, 0]), (1, [1, 1]), (1, [1, 2]))]
assert mode.get_match_phase() == phase.MATCH_OVER and mode.get_round_ko_count() == 0
assert not mode.reset_round()
{'world': world.get_path_name(), 'timer_seed_frames': 5940, 'paused_countdown': paused_countdown,
 'paused_round': paused_round, 'draw_replayed_round': 1, 'scores': scores, 'final_phase': str(mode.get_match_phase())}

# Run through Unreal MCP execute_python with PIE stopped.
folder = '/Game/Fight/Input'
name = 'IMC_FightGamepad'
assert not await call_tool('EditorToolset.EditorAppToolset.IsPIERunning')
assert not await call_tool('EditorToolset.AssetToolset.Exists', path=f'{folder}/{name}')
move, jump, crouch = [unreal.load_asset(f'{folder}/{asset_name}') for asset_name in (
    'IA_FightMoveHorizontal', 'IA_FightJump', 'IA_FightCrouch',
)]
assert all((move, jump, crouch))
tools = unreal.AssetToolsHelpers.get_asset_tools()
context = tools.create_asset(name, folder, unreal.InputMappingContext, unreal.InputMappingContext_Factory())
assert context
for key_name, action in (
    ('Gamepad_LeftX', move), ('Gamepad_DPad_Left', move), ('Gamepad_DPad_Right', move),
    ('Gamepad_FaceButton_Bottom', jump), ('Gamepad_DPad_Down', crouch),
):
    key = unreal.Key()
    key.set_editor_property('key_name', unreal.Name(key_name))
    context.map_key(action, key)

key_data = context.get_editor_property('default_key_mappings')
mappings = list(key_data.get_editor_property('mappings'))
for mapping in mappings:
    key_name = str(mapping.key.get_editor_property('key_name'))
    if key_name == 'Gamepad_DPad_Left':
        mapping.set_editor_property('modifiers', [unreal.new_object(unreal.InputModifierNegate, outer=context)])
    elif key_name == 'Gamepad_LeftX':
        mapping.set_editor_property('modifiers', [unreal.new_object(unreal.InputModifierDeadZone, outer=context)])
key_data.set_editor_property('mappings', mappings)
context.set_editor_property('default_key_mappings', key_data)
assert unreal.get_editor_subsystem(unreal.EditorAssetSubsystem).save_loaded_asset(context, False)
{'asset': context.get_path_name()}

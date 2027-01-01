# Run through Unreal MCP execute_python with PIE stopped.
assert not await call_tool('EditorToolset.EditorAppToolset.IsPIERunning')
folder = '/Game/Fight/Input'
actions = ('IA_FightSpecialOne', 'IA_FightSpecialTwo')
contexts = {'IMC_FightSpecialsKeyboard': ('O', 'P'),
            'IMC_FightSpecialsGamepad': ('Gamepad_LeftShoulder', 'Gamepad_RightTrigger')}
assets = unreal.get_editor_subsystem(unreal.EditorAssetSubsystem)
tools = unreal.AssetToolsHelpers.get_asset_tools()
for name in (*actions, *contexts):
    assert not assets.does_asset_exist(f'{folder}/{name}'), name

def create(name, kind, factory):
    asset = tools.create_asset(name, folder, kind, factory)
    assert asset, name
    return asset

created = [create(name, unreal.InputAction, unreal.InputAction_Factory()) for name in actions]
for name, keys in contexts.items():
    context = create(name, unreal.InputMappingContext, unreal.InputMappingContext_Factory())
    for action, key_name in zip(created[:len(actions)], keys):
        key = unreal.Key()
        key.set_editor_property('key_name', unreal.Name(key_name))
        context.map_key(action, key)
    created.append(context)
for asset in created:
    assert assets.save_loaded_asset(asset, False), asset.get_path_name()
{'assets': [asset.get_path_name() for asset in created], 'key_bindings': contexts}

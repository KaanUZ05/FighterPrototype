# Run through Unreal MCP execute_python with PIE stopped.
folder = '/Game/Fight/Input'
actions = ('IA_FightLightPunch', 'IA_FightHeavyPunch', 'IA_FightLightKick', 'IA_FightHeavyKick')
contexts = {
    'IMC_FightNormalsKeyboard': ('J', 'K', 'U', 'I'),
    'IMC_FightNormalsGamepad': ('Gamepad_FaceButton_Left', 'Gamepad_FaceButton_Top',
                                'Gamepad_FaceButton_Right', 'Gamepad_RightShoulder'),
}
assert not await call_tool('EditorToolset.EditorAppToolset.IsPIERunning')
for name in (*actions, *contexts):
    assert not await call_tool('EditorToolset.AssetToolset.Exists', path=f'{folder}/{name}'), name

tools = unreal.AssetToolsHelpers.get_asset_tools()
assets = unreal.get_editor_subsystem(unreal.EditorAssetSubsystem)

def create(name, asset_class, factory):
    asset = tools.create_asset(name, folder, asset_class, factory)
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

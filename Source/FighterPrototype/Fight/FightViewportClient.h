#pragma once

#include "Engine/GameViewportClient.h"
#include "FightViewportClient.generated.h"

UCLASS()
class FIGHTERPROTOTYPE_API UFightViewportClient : public UGameViewportClient
{
	GENERATED_BODY()

public:
	bool InputKey(const FInputKeyEventArgs& Event) override;
	bool InputAxis(const FInputKeyEventArgs& Event) override;
	void PostRender(UCanvas* Canvas) override;

private:
	bool RouteFightGamepad(const FInputKeyEventArgs& Event);
};

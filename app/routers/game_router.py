from fastapi import APIRouter, Depends

from app.helpers.auth import user_auth
from app.helpers.database_sdk.transaction import mongo_session
from app.helpers.modal_helpers import to_dict
from app.modals.Endpoint_modal import EndpointFactory
from app.modals.Game_Settings_modal import GameSettings
from app.schemas.game_settings_schema import GameSettingsRequestAndResponse

router = APIRouter(prefix="/game", tags=["Game"])
E = EndpointFactory(router.prefix)

GAME_GET_SETTINGS = E(path="/get_settings")


@router.get(GAME_GET_SETTINGS.path , response_model=GameSettingsRequestAndResponse)
@mongo_session(error_message="Failed to get game settings")
async def get_game_settings(user=Depends(user_auth)):
    """
    Get current game settings
    """
    game_settings = await GameSettings().load()
    return to_dict(game_settings)

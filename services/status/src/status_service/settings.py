from __future__ import annotations

from functools import lru_cache

from tsgs_common.settings import CommonSettings, PostgresSettings


class StatusSettings(CommonSettings, PostgresSettings):
    ws_replay_limit: int = 50


@lru_cache
def get_settings() -> StatusSettings:
    return StatusSettings()

from typing import Literal
from pydantic import BaseModel, Field, ConfigDict
from .irrigation_config import RuleInput


class TelemetryContract(BaseModel):
    model_config = ConfigDict(extra="allow", allow_inf_nan=False)
    schema_version: Literal[1]
    event_id: str = Field(min_length=1, max_length=80)
    boot_id: str = Field(min_length=1, max_length=80)
    sequence: int = Field(ge=0)
    timestamp: float = Field(ge=0)
    timestamp_quality: Literal["SYNCED", "ESTIMATED", "UNKNOWN"]
    moisture_percent: float | None = Field(default=None, ge=0, le=100)
    sensor_quality: Literal["VALID", "INVALID", "UNKNOWN", "STALE"]
    valve_commanded_state: bool = False
    raw_adc: int | None = Field(default=None, ge=0, le=4095)
    sample_age_ms: int | None = Field(default=None, ge=0)
    mode: (
        Literal["DISABLED", "MANUAL", "SEMI_AUTO", "AUTO", "SCHEDULED", "LOCKED"] | None
    ) = None
    calibrated: bool | None = None
    commissioned: bool | None = None
    emergency_locked: bool | None = None
    lock_recovery_id: str | None = Field(default=None, max_length=36)
    lock_recovery_ack: str | None = Field(default=None, max_length=36)
    irrigation_config: RuleInput | None = None


class AckContract(BaseModel):
    model_config = ConfigDict(extra="allow", allow_inf_nan=False)
    command_id: str = Field(min_length=1, max_length=36)
    status: Literal["ACKNOWLEDGED", "EXECUTING", "COMPLETED", "REJECTED", "FAILED"]
    event_id: str | None = Field(default=None, max_length=80)
    moisture_after: float | None = Field(default=None, ge=0, le=100)
    valve_commanded_state: bool | None = None

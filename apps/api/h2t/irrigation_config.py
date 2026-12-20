from pydantic import BaseModel, ConfigDict, Field, model_validator


class RuleInput(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)
    irrigation_mode: str = Field(
        default="DISABLED", pattern="^(AUTO|SEMI_AUTO|MANUAL|SCHEDULED|DISABLED)$"
    )
    start_threshold: float = Field(default=30, ge=0, le=100)
    target_moisture: float = Field(default=60, ge=0, le=100)
    target_delta: float = Field(default=20, gt=0, le=100)
    stop_mode: str = Field(
        default="COMBINED",
        pattern="^(ABSOLUTE_TARGET|RELATIVE_DELTA|FIXED_DURATION|COMBINED)$",
    )
    pulse_seconds: int = Field(default=30, ge=1, le=30)
    soak_seconds: int = Field(default=120, ge=1, le=3600)
    max_cycles: int = Field(default=10, ge=1, le=10)
    max_valve_on_seconds: int = Field(default=300, ge=1, le=300)
    max_session_seconds: int = Field(default=1800, ge=1, le=1800)
    max_daily_valve_on_seconds: int = Field(default=600, ge=1, le=900)
    cooldown_seconds: int = Field(default=3600, ge=1, le=86400)
    sensor_stale_timeout: int = Field(default=15, ge=1, le=120)
    minimum_moisture_improvement: float = Field(default=1, ge=0, le=100)
    offline_auto_enabled: bool = False

    @model_validator(mode="after")
    def safe(self):
        if self.start_threshold >= self.target_moisture:
            raise ValueError("Ngưỡng bắt đầu phải thấp hơn mục tiêu")
        if (
            self.pulse_seconds > self.max_valve_on_seconds
            or self.max_valve_on_seconds > self.max_daily_valve_on_seconds
            or self.pulse_seconds > self.max_session_seconds
        ):
            raise ValueError("Giới hạn thời gian không hợp lệ")
        return self

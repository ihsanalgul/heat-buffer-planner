"""Input and output of the planner. Bad input is refused here, before any calculation."""

from uuid import UUID, uuid5

from pydantic import AwareDatetime, BaseModel, Field, NonNegativeFloat, model_validator

PLAN_NAMESPACE = UUID("6f0a1c52-3f0e-4a55-9d0e-2b9a1f3f7c11")


class Buffer(BaseModel):
    capacity_kwh: NonNegativeFloat
    initial_kwh: NonNegativeFloat = 0

    @model_validator(mode="after")
    def initial_level_must_fit(self) -> "Buffer":
        if self.initial_kwh > self.capacity_kwh:
            raise ValueError("initial_kwh is larger than capacity_kwh")
        return self


class ElectricBoiler(BaseModel):
    max_heat_kwh: NonNegativeFloat
    cop: float = Field(gt=0, description="kWh of heat per kWh of electricity")


class GasBoiler(BaseModel):
    max_heat_kwh: NonNegativeFloat
    price_eur_per_kwh: NonNegativeFloat = Field(description="price per kWh of heat")


class PlanRequest(BaseModel):
    site_id: str = Field(min_length=1, max_length=100)
    start: AwareDatetime
    # Prices may be negative: that happens on real electricity markets.
    price_eur_per_kwh: list[float] = Field(min_length=24, max_length=120)
    demand_kwh: list[NonNegativeFloat] = Field(min_length=24, max_length=120)
    buffer: Buffer
    electric: ElectricBoiler
    gas: GasBoiler

    @model_validator(mode="after")
    def one_price_and_one_demand_per_hour(self) -> "PlanRequest":
        if len(self.price_eur_per_kwh) != len(self.demand_kwh):
            raise ValueError("price_eur_per_kwh and demand_kwh must have the same length")
        return self

    @property
    def hours(self) -> int:
        return len(self.demand_kwh)


class Schedule(BaseModel):
    """What to do in every hour. The buffer level is the level at the end of the hour."""

    electric_kwh: list[float]
    gas_kwh: list[float]
    buffer_level_kwh: list[float]


class Plan(BaseModel):
    plan_id: UUID
    site_id: str
    start: AwareDatetime
    model_version: str
    schedule: Schedule
    cost_eur: float
    # None when the boilers cannot meet the demand without a buffer.
    cost_without_buffer_eur: float | None
    savings_eur: float | None


def plan_id_for(site_id: str, start: AwareDatetime) -> UUID:
    """The same site and moment always give the same id, so a retry replaces, never duplicates."""
    return uuid5(PLAN_NAMESPACE, f"{site_id}|{start.timestamp()}")

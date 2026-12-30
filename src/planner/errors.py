class InfeasibleError(Exception):
    """No plan can meet the demand with these boilers and this buffer."""


class BrokenPlanError(Exception):
    """The model failed, or its answer breaks a physical limit."""

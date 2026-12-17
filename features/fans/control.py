"""Offline plans for optional fan presets using the native Creality commands.

This module never connects to a printer or executes a command. A future caller
must verify the live native definitions, ownership, readiness and safety gates
before using any plan. The native M106/M107 definitions remain unchanged.
"""

from dataclasses import dataclass
import math
import re


class FanPlanError(ValueError):
    """The supplied native state cannot safely be represented by this plan."""


@dataclass(frozen=True)
class FanContext:
    """Identity supplied by the caller's verified native-reference check."""

    model: str
    firmware: str
    reference_sha256: str

    def __post_init__(self):
        if (self.model != "F008" or self.firmware != "1.1.8.0" or
                not isinstance(self.reference_sha256, str) or
                not re.fullmatch(r"[0-9a-f]{64}", self.reference_sha256)):
            raise FanPlanError("A verified K2 Plus reference identity is required.")


def _number(value, low, high, name):
    if (type(value) not in (int, float) or not low <= value <= high or
            not math.isfinite(value)):
        raise FanPlanError("Invalid native " + name + ".")
    return float(value)


@dataclass(frozen=True)
class FanSnapshot:
    context: FanContext
    minimums: tuple
    values: tuple

    def __post_init__(self):
        if not isinstance(self.context, FanContext):
            raise FanPlanError("A verified reference identity is required.")
        if not isinstance(self.minimums, tuple) or len(self.minimums) != 2:
            raise FanPlanError("Incomplete native fan minimums.")
        if not isinstance(self.values, tuple) or len(self.values) != 2:
            raise FanPlanError("Incomplete native fan values.")
        for minimum in self.minimums:
            if _number(minimum, 0, 255, "fan minimum") >= 255:
                raise FanPlanError("Native fan minimum must be below 255.")
        for value in self.values:
            _number(value, 0, 1, "fan output")


def capture(status, context):
    """Capture the two supported native outputs from one status response.

    Qmode changes the native speed mapping. Refuse it rather than guessing
    how to restore a value that the native macro may have limited.
    """
    if not isinstance(status, dict):
        raise FanPlanError("Native fan status is unavailable.")
    try:
        params = status["gcode_macro PRINTER_PARAM"]
        qmode = status["gcode_macro Qmode"]
        fans = params["fans"]
        flag = qmode["flag"]
        if type(fans) is not int or fans != 3 or type(flag) is not int or flag != 0:
            raise FanPlanError("The native fan profile or Qmode is unsupported.")
        minimums = tuple(_number(params["fan%d_min" % n], 0, 255, "fan minimum")
                         for n in (0, 2))
        values = tuple(_number(status["output_pin fan%d" % n]["value"], 0, 1,
                               "fan output") for n in (0, 2))
    except (KeyError, TypeError) as error:
        raise FanPlanError("Native fan status is incomplete.") from error
    return FanSnapshot(context, minimums, values)


def plan_set(snapshot, channel, speed):
    """Plan one native command using the native 0-255 input scale.

    The native macro retains its minimum-speed handling. Only part and
    auxiliary cooling are supported. Automatic and chamber fans are excluded.
    """
    if not isinstance(snapshot, FanSnapshot):
        raise FanPlanError("A captured native fan state is required.")
    if type(channel) is not int or channel not in (0, 2):
        raise FanPlanError("Only native fan channels 0 and 2 are supported.")
    if type(speed) is not int or not 0 <= speed <= 255:
        raise FanPlanError("Native fan speed must be an integer from 0 to 255.")
    if speed == 0:
        return "M107 P%d" % channel
    return "M106 P%d S%d" % (channel, speed)


def plan_restore(saved, current):
    """Plan restoration through native macros, rejecting unrepresentable state.

    Return commands separately so a future caller can stop on the first error.
    This function does not send them or retry any operation.
    """
    if not isinstance(saved, FanSnapshot) or not isinstance(current, FanSnapshot):
        raise FanPlanError("Two captured native fan states are required.")
    if saved.context != current.context or saved.minimums != current.minimums:
        raise FanPlanError("Native identity or fan parameters changed since capture.")
    commands = []
    for channel, minimum, value, now in zip((0, 2), saved.minimums,
                                             saved.values, current.values):
        if abs(value - now) <= 1e-8:
            continue
        if value == 0:
            commands.append("M107 P%d" % channel)
            continue
        raw = value * 255
        if raw <= minimum:
            raise FanPlanError("Saved output cannot be represented by native M106.")
        speed = round((raw - minimum) * 255 / (255 - minimum), 8)
        if not 0 < speed <= 255:
            raise FanPlanError("Saved output cannot be represented by native M106.")
        restored = (minimum + (255 - minimum) * speed / 255) / 255
        if abs(restored - value) > 1e-8:
            raise FanPlanError("Saved output cannot be represented accurately.")
        commands.append("M106 P%d S%s" % (channel, format(speed, ".8f").rstrip("0").rstrip(".")))
    return tuple(commands)

from volante_telemetria.config import Config
from volante_telemetria.input_state import (
    InputMapper,
    apply_curve,
    apply_deadzone,
    clamp,
)


def make_mapper(**controller):
    config = Config()
    config.data["controller"].update(controller)
    return InputMapper(config)


def test_clamp():
    assert clamp(2, -1, 1) == 1
    assert clamp(-2, -1, 1) == -1
    assert clamp(0.3, -1, 1) == 0.3


def test_deadzone_centered():
    assert apply_deadzone(0.02, 0.05) == 0.0
    assert apply_deadzone(-0.02, 0.05) == 0.0
    assert apply_deadzone(1.0, 0.0) == 1.0
    assert apply_deadzone(-1.0, 0.0) == -1.0
    assert apply_deadzone(0.55, 0.1) > 0


def test_deadzone_trigger():
    assert apply_deadzone(0.02, 0.05, centered=False) == 0.0
    result = apply_deadzone(1.0, 0.05, centered=False)
    assert abs(result - 1.0) < 1e-9


def test_curve():
    assert apply_curve(0.5, 1.0) == 0.5
    assert apply_curve(0.5, 2.0) == 0.25
    assert apply_curve(-0.5, 2.0) == -0.25


def test_packet_normalization():
    mapper = make_mapper(deadzone=0.0, trigger_deadzone=0.0)
    state = mapper.update_from_packet(
        {
            "steer": -0.5,
            "throttle": 1.5,
            "brake": -1,
            "buttons": {"shiftUp": True, "drs": 1, "unknown": True},
            "seq": 42,
        },
        "phone-test",
    )
    assert state.steer == -0.5
    assert state.throttle == 1.0
    assert state.brake == 0.0
    assert state.buttons["shift_up"] is True
    assert state.buttons["drs"] is True
    assert "unknown" not in state.buttons
    assert state.seq == 42
    assert state.client == "phone-test"
    assert state.active is True


def test_list_buttons():
    mapper = make_mapper()
    state = mapper.update_from_packet({"buttons": ["a", "rb", "bogus"]}, "phone")
    assert state.buttons["a"] is True
    assert state.buttons["rb"] is True
    assert "bogus" not in state.buttons


def test_invert_and_smoothing():
    mapper = make_mapper(deadzone=0.0, steer_invert=True, smoothing=0.5)
    first = mapper.update_from_packet({"steer": 1.0}, "phone")
    assert first.steer == -0.5
    second = mapper.update_from_packet({"steer": 1.0}, "phone")
    assert second.steer == -0.75
    mapper.update_from_packet({"steer": -1.0}, "phone")
    third = mapper.update_from_packet({"steer": -1.0}, "phone")
    assert third.steer > 0.5


def test_bad_values_are_ignored():
    mapper = make_mapper()
    state = mapper.update_from_packet(
        {"steer": "abc", "throttle": None, "brake": float("nan"), "seq": "x"},
        "phone",
    )
    assert state.steer == 0.0
    assert state.throttle == 0.0
    assert state.brake == 0.0
    assert state.seq == 0


def test_reset():
    mapper = make_mapper()
    mapper.update_from_packet({"steer": 1, "throttle": 1}, "phone")
    state = mapper.reset()
    assert state.active is False
    assert state.steer == 0
    assert state.throttle == 0
    assert any(state.buttons.values()) is False

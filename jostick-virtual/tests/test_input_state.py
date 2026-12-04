from jostick_virtual.input_state import InputMapper, apply_stick_deadzone


class DummyConfig:
    def __init__(self, data=None):
        self.data = data or {}

    def get(self, key, default=None):
        node = self.data
        for part in key.split("."):
            if not isinstance(node, dict) or part not in node:
                return default
            node = node[part]
        return node


def test_stick_deadzone_zeroes_small_values():
    x, y = apply_stick_deadzone(0.05, 0.0, 0.1)
    assert x == 0.0 and y == 0.0


def test_mapper_normalizes_packet():
    mapper = InputMapper(DummyConfig({"controller": {"stick_deadzone": 0.0, "trigger_deadzone": 0.0, "stick_curve": 1.0, "smoothing": 0.0}}))
    state = mapper.update_from_packet({"lx": 0.5, "ly": -1.0, "rx": -0.25, "ry": 0.25, "lt": 0.3, "rt": 1.2, "buttons": ["a", "start"], "seq": 7}, "phone")
    # stick magnitude is clamped to 1.0 (circular)
    assert abs((state.lx ** 2 + state.ly ** 2) ** 0.5 - 1.0) < 1e-6
    assert state.lx > 0 and state.ly < 0
    assert abs(state.rx - (-0.25)) < 1e-6
    assert abs(state.ry - 0.25) < 1e-6
    assert state.lt == 0.3
    assert state.rt == 1.0
    assert state.buttons["a"] is True
    assert state.buttons["start"] is True
    assert state.seq == 7
    assert state.active is True


def test_reset_clears_state():
    mapper = InputMapper(DummyConfig())
    mapper.update_from_packet({"lx": 1}, "phone")
    state = mapper.reset()
    assert state.active is False
    assert state.lx == 0.0

"""Native macOS mouse playback.

pynput's mouse controller builds every mouse event with zero motion delta
(kCGMouseEventDeltaX / kCGMouseEventDeltaY), no click count
(kCGMouseEventClickState) and scrolls in pixel units it multiplies by 10.
Finder and most apps do not read those fields, but games do: a replayed move
then carries no delta (so a camera does not turn), a click has no click state,
and a scroll is ten times too big.

This module builds mouse events the way macOS builds them for hardware: the
recorded position, the delta since the previous event, drag event types while a
button is held, the click count for repeated clicks, and scroll lines in the
recorded amount. Keyboard input still goes through pynput.
"""

from sys import platform as _platform
from time import perf_counter


def _double_click_interval():
    try:
        from AppKit import NSEvent

        return float(NSEvent.doubleClickInterval())
    except Exception:
        return 0.5


class MacMousePlayback:
    """Posts mouse events with the same fields real hardware input has."""

    def __init__(self, quartz, source):
        from pynput.mouse import Button as _Button

        self._q = quartz
        self._source = source
        self._last = None  # (x, y) of the last posted mouse event
        self._held = None  # button tuple while a button is down
        self._click_state = 0
        self._last_press = None  # (event_name, x, y, perf_counter)
        self._double_click_interval = _double_click_interval()
        self._buttons = {}
        for name, button in (
            ("leftClickEvent", _Button.left),
            ("rightClickEvent", _Button.right),
            ("middleClickEvent", _Button.middle),
        ):
            (down, up, drag), number = button.value
            self._buttons[name] = (down, up, drag, number)

    # -- internals -------------------------------------------------------
    def _deltas(self, x, y):
        if self._last is None:
            # First event of the run: measure against where the pointer is.
            try:
                q = self._q
                pos = q.CGEventGetLocation(q.CGEventCreate(None))
                return int(round(x - pos.x)), int(round(y - pos.y))
            except Exception:
                return 0, 0
        return int(round(x - self._last[0])), int(round(y - self._last[1]))

    def _make(self, event_type, x, y, button_number):
        q = self._q
        event = q.CGEventCreateMouseEvent(
            self._source, event_type, (x, y), button_number
        )
        if event is None:
            return None
        dx, dy = self._deltas(x, y)
        q.CGEventSetIntegerValueField(event, q.kCGMouseEventDeltaX, dx)
        q.CGEventSetIntegerValueField(event, q.kCGMouseEventDeltaY, dy)
        self._last = (x, y)
        return event

    def _post(self, event, click_state=None):
        if event is None:
            return
        if click_state is not None:
            self._q.CGEventSetIntegerValueField(
                event, self._q.kCGMouseEventClickState, click_state
            )
        self._q.CGEventPost(self._q.kCGHIDEventTap, event)

    # -- public ----------------------------------------------------------
    def move(self, x, y):
        """Post one cursor move; becomes a drag while a button is held."""
        q = self._q
        if self._held is not None:
            _down, _up, drag, number = self._held
            self._post(self._make(drag, x, y, number), self._click_state or 1)
        else:
            self._post(self._make(q.kCGEventMouseMoved, x, y, 0))

    def press(self, event_name, x, y):
        button = self._buttons.get(event_name)
        if button is None:
            return
        down, _up, _drag, number = button
        if self._last is None or (
            int(round(x)) != int(round(self._last[0]))
            or int(round(y)) != int(round(self._last[1]))
        ):
            # A click never moves the pointer by itself; hardware sends the
            # move first, so the game sees the pointer arrive before the click.
            self.move(x, y)
        now = perf_counter()
        last = self._last_press
        if (
            last is not None
            and last[0] == event_name
            and abs(x - last[1]) <= 4
            and abs(y - last[2]) <= 4
            and now - last[3] <= self._double_click_interval
        ):
            self._click_state += 1
        else:
            self._click_state = 1
        self._last_press = (event_name, x, y, now)
        self._held = button
        self._post(self._make(down, x, y, number), self._click_state)

    def release(self, event_name, x, y):
        button = self._buttons.get(event_name)
        if button is None:
            return
        _down, up, _drag, number = button
        self._post(self._make(up, x, y, number), self._click_state or 1)
        self._held = None

    def scroll(self, dx, dy):
        q = self._q
        event = q.CGEventCreateScrollWheelEvent(
            self._source,
            q.kCGScrollEventUnitLine,
            2,
            int(round(dy)),
            int(round(dx)),
        )
        if event is None:
            return
        if self._last is not None:
            try:
                q.CGEventSetLocation(event, (self._last[0], self._last[1]))
            except Exception:
                pass
        q.CGEventPost(q.kCGHIDEventTap, event)

    def release_all(self):
        """Release a button left down, for example when playback is stopped."""
        if self._held is None:
            return
        _down, up, _drag, number = self._held
        x, y = self._last or (0.0, 0.0)
        self._post(self._make(up, x, y, number), self._click_state or 1)
        self._held = None


def make_mac_mouse_playback():
    """Return a MacMousePlayback on macOS, or None so pynput is used instead."""
    if _platform != "darwin":
        return None
    try:
        import Quartz
        from Quartz import (
            CGEventSourceCreate,
            CGEventSourceSetLocalEventsSuppressionInterval,
            kCGEventSourceStatePrivate,
        )

        source = CGEventSourceCreate(kCGEventSourceStatePrivate)
        if source is not None:
            CGEventSourceSetLocalEventsSuppressionInterval(source, 0.0)
        return MacMousePlayback(Quartz, source)
    except Exception:
        return None

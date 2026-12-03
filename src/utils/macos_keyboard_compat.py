from contextlib import contextmanager
from sys import platform


_EVENT_TIME_ATTR = "_lmr_event_time"


def prepare_pynput_keyboard_listener():
    """Avoid a Carbon keyboard-layout lookup from pynput's worker thread."""
    if platform != "darwin":
        return

    from pynput.keyboard import _darwin as mac_keyboard

    @contextmanager
    def listener_keycode_context():
        # pynput's macOS listener does not use this context when decoding
        # events; it reads the Unicode string from each Quartz keyboard event.
        # The Carbon TIS lookup here can abort on newer macOS when called from
        # the listener's background thread.
        yield (None, None)

    mac_keyboard.keycode_context = listener_keycode_context


def prepare_pynput_event_timestamps():
    """Expose when macOS actually saw each captured event.

    pynput calls our handlers on the event-tap thread, so timing an event with
    ``time()`` inside a handler also counts however long that callback waited
    to run (GIL contention, queued mouse moves, other callbacks).
    ``CGEventGetTimestamp`` is the moment the WindowServer received the event,
    which is the number a recording needs.
    """
    if platform != "darwin":
        return

    from Quartz import CGEventGetTimestamp
    from pynput.keyboard import _darwin as mac_keyboard
    from pynput.mouse import _darwin as mac_mouse

    def stamp_handled_events(listener_class):
        original = listener_class._handle_message
        if getattr(original, "_lmr_event_time_stamped", False):
            return

        def _handle_message(self, proxy, event_type, event, refcon, injected):
            try:
                # CGEvent timestamps are nanoseconds on the mach clock.
                stamp = CGEventGetTimestamp(event) / 1e9
            except Exception:
                stamp = None
            if not stamp or stamp < 0:
                # The WindowServer never stamped this event (0 is its
                # "unstamped" value). Report it as unknown rather than as a
                # real time of 0 on a clock that starts near boot.
                stamp = None
            setattr(self, _EVENT_TIME_ATTR, stamp)
            return original(self, proxy, event_type, event, refcon, injected)

        _handle_message._lmr_event_time_stamped = True
        listener_class._handle_message = _handle_message

    stamp_handled_events(mac_keyboard.Listener)
    stamp_handled_events(mac_mouse.Listener)


def prepare_pynput_event_source():
    """Attach a private CGEventSource to every event pynput posts.

    pynput creates its events with a NULL source, so they carry no source
    attribution and are subject to the default local-events suppression
    interval. Posting from a private source whose suppression interval is zero
    is what makes synthetic input land as promptly as hardware input.

    Returns the source, or ``None`` when it could not be created.
    """
    if platform != "darwin":
        return None

    import Quartz

    existing = getattr(
        getattr(Quartz, "CGEventCreateKeyboardEvent", None),
        "_lmr_event_source",
        None,
    )
    if existing is not None:
        return existing

    from Quartz import (
        CGEventSourceCreate,
        CGEventSourceSetLocalEventsSuppressionInterval,
        kCGEventSourceStatePrivate,
    )
    from pynput.keyboard import _darwin as mac_keyboard

    source = CGEventSourceCreate(kCGEventSourceStatePrivate)
    if source is None:
        return None
    CGEventSourceSetLocalEventsSuppressionInterval(source, 0.0)

    def with_source(function):
        if getattr(function, "_lmr_event_source", None) is not None:
            return function

        def wrapper(*args, **kwargs):
            args = list(args)
            if args and args[0] is None:
                args[0] = source
            return function(*args, **kwargs)

        wrapper._lmr_event_source = source
        return wrapper

    mac_keyboard.CGEventCreateKeyboardEvent = with_source(
        mac_keyboard.CGEventCreateKeyboardEvent
    )

    # pynput's mouse controller reaches its event creators through the Quartz
    # module, so they are patched there rather than on pynput.
    for name in (
        "CGEventCreateMouseEvent",
        "CGEventCreateScrollWheelEvent",
        "CGEventCreateKeyboardEvent",
    ):
        current = getattr(Quartz, name, None)
        if current is None:
            continue
        try:
            setattr(Quartz, name, with_source(current))
        except Exception:
            pass

    return source


def event_timestamp(listener):
    """Timestamp (seconds, mach clock) of the event *listener* is handling.

    Returns ``None`` when the listener cannot report one, for example on
    platforms other than macOS.
    """
    if listener is None:
        return None
    return getattr(listener, _EVENT_TIME_ATTR, None)

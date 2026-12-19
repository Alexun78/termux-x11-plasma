# KDE (bugs.kde.org, product kwin)

**Title:** Nested KWin on X11: one mouse wheel click scrolls 120 times too far (axis delta 1200 instead of 10)

SUMMARY
When KWin runs nested in an X11 window (`kwin_wayland --x11-display :0`), each wheel click is sent with an axis delta of 1200 instead of 10. Applications that use the axis value jump by whole pages.

In `X11WindowedBackend::handleButtonPress()` (src/backends/x11/x11_windowed_backend.cpp), `delta` is already in v120 units (±120) and is then multiplied by the step distance:

    const int delta = (event->detail == XCB_BUTTON_INDEX_4 || event->detail == 6) ? -120 : 120;
    static const qreal s_defaultAxisStepDistance = 10.0;
    ...
    Q_EMIT m_pointerDevice->pointerAxisChanged(axis, delta * s_defaultAxisStepDistance, delta, ...

The first value should probably be `delta / 120.0 * s_defaultAxisStepDistance`.

STEPS TO REPRODUCE
1. Run KWin nested on an X11 server.
2. Open a long page in Firefox (Wayland).
3. Turn the wheel by one click.

OBSERVED RESULT
The page moves by 13680 px per click.

EXPECTED RESULT
About 3 lines. With the delta corrected to ±10, the same test gives 114 px per click.

SOFTWARE/OS VERSIONS
KDE Plasma / KWin 6.8.4, Arch Linux ARM, Firefox 161.0.1. The same code is still in master (read on 2026-12-19, not run).

ADDITIONAL INFORMATION
Measured with button press events sent to the nested KWin window. The corrected value was tested with a small LD_PRELOAD library, not with a rebuilt KWin.

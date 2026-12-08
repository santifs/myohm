# Power management

The nPM1304 manages board power. The nRF5340 uses slower Bluetooth intervals while idle, and the analog front end returns to hibernate after a sweep.

A short button press wakes the board or restarts fast advertising while the board is disconnected. Hold the button until the long LED pulse, then release to power down. USB power prevents entry into ship mode.

See the [hardware validation status](../../../docs/hardware-audit.md) for outstanding battery, charging and power checks.

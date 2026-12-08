# Safety and security reports

Use GitHub’s **Report a vulnerability** option in the Security tab when available to report safety or security issues. Include the hardware revision and firmware version. Keep sensitive technical details, participant data and credentials out of public issues.

Do not connect the device to a person outside an ethics-approved research protocol, and read the [safety guidance](README.md#safety) first. USB, SWD and bench instruments can create additional current paths: disconnect them before any on-body measurement. See the [hardware validation status](docs/hardware-audit.md).

## Measurement data

Bluetooth measurements use an unauthenticated connection. Keep sensitive participant data off this setup. Mobile captures and web history are stored locally. JSON exports can contain device identifiers and timestamps, so check the contents before sharing. Clear the browser history for the app on shared computers.

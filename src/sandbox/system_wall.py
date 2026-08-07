"""Asks Linux to lock the current process, with a feature called Landlock."""

import ctypes
import os

# Numbers from the Linux documentation of Landlock.
CREATE_RULESET, RESTRICT_SELF = 444, 446
ASK_VERSION = 1
NO_NEW_PRIVILEGES = 38
FILE_ACTIONS_BY_VERSION = {1: 13, 2: 14, 3: 15, 5: 16}  # how many actions each version knows
NETWORK_VERSION, SCOPE_VERSION = 4, 6
ALL_NETWORK = 0b11  # open a TCP port, connect to a TCP port
ALL_SCOPES = 0b11  # reach other processes by socket, by signal

_linux = ctypes.CDLL(None, use_errno=True)


class _Ruleset(ctypes.Structure):
    """Everything that is forbidden from now on."""

    _fields_ = [
        ("files", ctypes.c_uint64),
        ("network", ctypes.c_uint64),
        ("scopes", ctypes.c_uint64),
    ]


def lock_process() -> None:
    """Forbid files, programs and TCP connections, forever."""
    rules = _forbid_everything(_call(CREATE_RULESET, None, 0, ASK_VERSION))
    ruleset = _call(CREATE_RULESET, ctypes.byref(rules), ctypes.sizeof(rules), 0)
    try:
        _check(_linux.prctl(NO_NEW_PRIVILEGES, *map(ctypes.c_ulong, (1, 0, 0, 0))))
        _call(RESTRICT_SELF, ruleset, 0)
    finally:
        os.close(ruleset)


def _forbid_everything(version: int) -> _Ruleset:
    """Forbid all that this version of Landlock knows."""
    file_actions = max(n for v, n in FILE_ACTIONS_BY_VERSION.items() if v <= version)
    return _Ruleset(
        files=(1 << file_actions) - 1,
        network=ALL_NETWORK if version >= NETWORK_VERSION else 0,
        scopes=ALL_SCOPES if version >= SCOPE_VERSION else 0,
    )


def _call(number: int, *arguments: object) -> int:
    """Call Linux directly, because Python has no function for Landlock."""
    converted = [ctypes.c_long(a) if isinstance(a, int) else a for a in arguments]
    return _check(_linux.syscall(ctypes.c_long(number), *converted))


def _check(result: int) -> int:
    if result < 0:
        error = ctypes.get_errno()
        raise OSError(error, os.strerror(error))
    return result

from fastapi import params

segment = "v1"

# The gateway in front of the app authenticates its callers; the app itself has no
# per-user accounts, so every route here serves any caller the gateway lets through.
dependencies: tuple[params.Depends, ...] = ()

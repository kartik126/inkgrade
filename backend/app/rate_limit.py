# Rate limiting via slowapi — applied to auth endpoints to slow down brute-force
# attempts. Limits are per remote address (X-Forwarded-For aware via SlowAPI's
# default key function).
from slowapi import Limiter
from slowapi.util import get_remote_address

# Module-level singleton — imported by routers via decorator.
limiter = Limiter(key_func=get_remote_address)

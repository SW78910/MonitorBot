# gunicorn.conf.py
import multiprocessing

# Where to listen
bind = "127.0.0.1:8000"   # or "0.0.0.0:8000" for all interfaces

# Concurrency
workers = multiprocessing.cpu_count() * 2 + 1   # starting heuristic
# worker_class = "gthread"   # uncomment to use threads
# threads = 4                 # threads per worker (if using gthread)

# Timeouts
timeout = 300           # if a worker is silent this long, kill+restart it
graceful_timeout = 300  # time for workers to finish on reload/shutdown
keepalive = 5           # (sync workers ignore keep-alive)

# Stability & lifecycle (optional)
# max_requests = 0           # >0 can mitigate memory leaks by recycling workers
# max_requests_jitter = 0

# Logging
accesslog = "-"         # stdout
errorlog = "-"          # stderr
loglevel = "info"

# Dev convenience: hot-reload (dev only; not with preload_app)
# reload = True

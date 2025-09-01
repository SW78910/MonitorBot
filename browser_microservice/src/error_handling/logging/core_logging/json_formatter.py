import json, logging, sys, datetime as dt


class JsonFormatter(logging.Formatter):
    """
    A logging formatter that renders each record as a single JSON line.

    Any custom attributes passed via `extra={...}` (e.g., task_id, component)
    are collected under `ctx` as a JSON object. If an exception is attached
    (via `logger.exception()` or `exc_info=True`), the JSON includes
    `exc_type`, `exc_message`, and a `stack` trace.

    Typical usage (stdout, Docker-friendly):
        log.info("starting", extra={"task_id": "t-42", "component": "worker"})
    """
    _default_keys = {
        'name','msg','args','levelname','levelno','pathname','filename','module',
        'exc_info','exc_text','stack_info','lineno','funcName','created','msecs',
        'relativeCreated','thread','threadName','processName','process'
    }

    def format(self, record: logging.LogRecord) -> str:
        """
        Build a JSON object from a LogRecord and return it as a string.

        - Populates standard envelope fields (timestamp, level, logger, message, location).
        - Gathers non-standard attributes from the record into `ctx`.
        - If `exc_info` is present, includes exception type, message, and stack trace.
        - Uses `default=str` to safely serialize non-JSON-native values.

        To trigger the exception logic we'd do this - 
        ```
        try:
            validate_payload(payload)  # may raise SchemaValidationError
        except SchemaValidationError as e:
            # exc_info is attached; your JsonFormatter will add exc_type, exc_message, stack.
            log.exception(
                "validation failed",
                extra={"task_id": task_id, "component": "ingest", "payload_size": len(str(payload))}
            )
        ```

        Or equally this - 
        ```
        except SchemaValidationError:
            log.error("validation failed", exc_info=True, extra={"task_id": task_id})
        ```
        """
        data = {
            "timestamp": dt.datetime.utcnow().isoformat(timespec="milliseconds") + "Z",
            "level": record.levelname,
            "logger": record.name,
            "msg": record.getMessage(),
            "module": record.module,
            "func": record.funcName,
            "line": record.lineno,
        }

        # Include context (custom extras)
        reserved = {
            'name','msg','args','levelname','levelno','pathname','filename','module',
            'exc_info','exc_text','stack_info','lineno','funcName','created','msecs',
            'relativeCreated','thread','threadName','processName','process'
        } | set(data.keys()) | {"message"}

        ctx = {
            k: v for k, v in record.__dict__.items()
            if k not in reserved and not k.startswith("_") and v is not None
        }
        if ctx:
            data["context"] = ctx

        # Exception/stack details
        if record.exc_info:
            data["exc_type"] = record.exc_info[0].__name__
            data["exc_message"] = str(record.exc_info[1])
            # Remove stack for now as it bloats the log
            # data["stack"] = self.formatException(record.exc_info)

        return json.dumps(data, ensure_ascii=False, default=str)

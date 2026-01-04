# app/db/tx.py
import contextvars
import dataclasses
import inspect
import json
import logging
import os
import re
import traceback
from functools import wraps
from typing import Any, Callable, Dict, Iterable, Optional, List

from fastapi import HTTPException
from pymongo import WriteConcern
from pymongo.errors import PyMongoError, DuplicateKeyError
from pymongo.read_concern import ReadConcern

from app.config import config  # uses your existing config (send_warning, db_session, db_write, etc.)

DEFAULT_ERR = "Database transaction failed and was rolled back."
DEBUG = os.getenv("DEBUG", "false").lower() == "true"

logger = logging.getLogger(__name__)

# ---- Context vars for session + metadata ----
_ctx_session: contextvars.ContextVar = contextvars.ContextVar("mongo_session", default=None)
_ctx_depth: contextvars.ContextVar = contextvars.ContextVar("mongo_tx_depth", default=0)
_ctx_meta: contextvars.ContextVar = contextvars.ContextVar("mongo_tx_meta", default=None)  # auto-harvested ids
_ctx_ops: contextvars.ContextVar = contextvars.ContextVar("mongo_tx_recent_ops", default=None)  # recent db ops

# Which keys to auto-capture
_ID_KEY_RE = re.compile(r"(?:^|_)(?:id|ids)$", re.IGNORECASE)
_WHITELIST_NAMES = {"organization", "message", "user"}
_MAX_RECENT_OPS = 10


def current_session():
    """Return the session bound to current transactional context (or None)."""
    return _ctx_session.get()


# ---------- Safe serialization + harvesting ----------

def _is_primitive(v: Any) -> bool:
    return isinstance(v, (str, int, float, bool)) or v is None


def _safe_str(s: str) -> str:
    if re.search(r"(password|token|secret|key)", s, flags=re.I):
        return "[REDACTED]"
    return s if len(s) <= 1000 else s[:1000] + "...[truncated]"


def _safe_value(v: Any) -> Any:
    if _is_primitive(v):
        return _safe_str(v) if isinstance(v, str) else v
    try:
        return _safe_str(str(v))
    except Exception:
        return "[unserializable]"


def _iter_mapping_items(obj: Any) -> Iterable[tuple[str, Any]]:
    if isinstance(obj, dict):
        return obj.items()
    if dataclasses.is_dataclass(obj):
        try:
            return dataclasses.asdict(obj).items()  # type: ignore
        except Exception:
            pass
    for meth in ("model_dump", "dict"):
        if hasattr(obj, meth) and callable(getattr(obj, meth)):
            try:
                return getattr(obj, meth)().items()  # type: ignore
            except Exception:
                pass
    if hasattr(obj, "__dict__"):
        try:
            return vars(obj).items()
        except Exception:
            pass
    return []


def _harvest_from_mapping(prefix: str, mapping: Dict[str, Any], out: Dict[str, Any], budget: List[int]):
    for k, v in mapping.items():
        if budget[0] <= 0:
            return
        kl = k.lower()
        if _ID_KEY_RE.search(kl) or kl in _WHITELIST_NAMES:
            out[f"{prefix}{k}"] = _safe_value(v)
            budget[0] -= 1
        if isinstance(v, dict) and budget[0] > 0:
            if k in ("filter", "query", "update", "doc", "document", "$set", "$match", "$lookup", "pipeline"):
                _harvest_from_mapping(prefix + k + ".", v, out, budget)


def _harvest_ids(data: Any, out: Dict[str, Any], budget: List[int], prefix: str = ""):
    if budget[0] <= 0:
        return
    if isinstance(data, dict):
        _harvest_from_mapping(prefix, data, out, budget)
        return
    if isinstance(data, (list, tuple, set)):
        for i, item in enumerate(data):
            if budget[0] <= 0 or i >= 5:
                break
            _harvest_ids(item, out, budget, prefix=f"{prefix}{i}.")
        return
    items = _iter_mapping_items(data)
    if items:
        _harvest_from_mapping(prefix, dict(items), out, budget)


def _collect_auto_context(sig, args, kwargs) -> Dict[str, Any]:
    bound = sig.bind_partial(*args, **kwargs)
    bound.apply_defaults()
    out: Dict[str, Any] = {}
    budget: List[int] = [40]
    for name, val in bound.arguments.items():
        if val is None:
            continue
        _harvest_ids({name: val}, out, budget)
        if name == "self":
            for attr in ("auction_id", "item_id", "user_id", "owner_id", "buyer_id", "seller_id", "_id"):
                if hasattr(val, attr) and budget[0] > 0:
                    out[f"self.{attr}"] = _safe_value(getattr(val, attr))
                    budget[0] -= 1
    return out


def _compact_doc(d: dict) -> dict:
    show: Dict[str, Any] = {}
    count = 0
    keys = ("_id", "id", "auction_id", "item_id", "user_id", "owner_id", "buyer_id", "seller_id",
            "$set", "$match", "filter", "query")
    for key in keys:
        if key in d:
            val = d[key]
            if key in ("$set", "$match") and isinstance(val, dict):
                show[key] = _compact_doc(val)
            else:
                show[key] = _safe_value(val)
            count += 1
    for k, v in d.items():
        if count >= 6:
            break
        if k in show:
            continue
        if _ID_KEY_RE.search(k) or k in ("name", "title", "status", "amount"):
            show[k] = _safe_value(v)
            count += 1
    return show


def _snapshot_args(args: tuple) -> Any:
    out: List[Any] = []
    for a in args[:3]:
        if isinstance(a, dict):
            out.append(_compact_doc(a))
        elif isinstance(a, (list, tuple)) and a and isinstance(a[0], dict):
            out.append([_compact_doc(a[0])])
        else:
            out.append(_safe_value(a))
    if len(args) > 3:
        out.append(f"...(+{len(args) - 3} more)")
    return out


def _snapshot_kwargs(kwargs: dict) -> dict:
    out: Dict[str, Any] = {}
    for k, v in list(kwargs.items())[:6]:
        if k == "session":
            continue
        out[k] = _compact_doc(v) if isinstance(v, dict) else _safe_value(v)
    if len(kwargs) > 6:
        out["..."] = f"(+{len(kwargs) - 6} more)"
    return out


def _format_exc_for_warning(prefix: str, e: BaseException, ctx: Dict[str, Any], ops: List[Dict[str, Any]]) -> str:
    tb = "".join(traceback.format_exception(type(e), e, e.__traceback__))
    ctx_json = json.dumps(ctx, ensure_ascii=False, indent=2)
    ops_json = json.dumps(ops[-_MAX_RECENT_OPS:], ensure_ascii=False, indent=2)
    return f"""{prefix}
        Context:
        ```json
        {ctx_json}
        ```
        Recent DB ops (most recent last):
        ```json
        {ops_json}\n
        ```
        Exception:
        ```json
        {tb}
        ```"""


# ---------- Session-bound collection that records ops ----------

class _SessionBoundCollection:
    """Wrap a Motor/PyMongo collection so all calls use the active session and get recorded."""

    def __init__(self, coll, session):
        self._coll = coll
        self._session = session

    def __getattr__(self, name):
        attr = getattr(self._coll, name)
        if not callable(attr):
            return attr

        async def _wrapped(*args, **kwargs):
            if self._session is None:
                raise RuntimeError("Attempted DB op without active transaction/session")
            if "session" in kwargs and kwargs["session"] is not self._session:
                raise RuntimeError("Mismatched Mongo session in transactional context")

            # record compact snapshot of the call
            ops = _ctx_ops.get() or []
            try:
                snapshot = {"method": name, "args": _snapshot_args(args), "kwargs": _snapshot_kwargs(kwargs)}
                compact_ids: Dict[str, Any] = {}
                _harvest_ids({"args": args, "kwargs": kwargs}, compact_ids, [12])
                snapshot["ids"] = compact_ids
            except Exception:
                snapshot = {"method": name, "note": "snapshot failed"}

            if len(ops) >= _MAX_RECENT_OPS:
                ops = ops[-(_MAX_RECENT_OPS - 1):]
            ops.append(snapshot)
            _ctx_ops.set(ops)

            kwargs["session"] = self._session
            return await attr(*args, **kwargs)

        return _wrapped


def tx_coll(collection_name: str):
    """Return a collection wrapper that ALWAYS uses the current transaction session and records ops."""
    sess = current_session()
    coll = config.db_write(collection_name)
    return _SessionBoundCollection(coll, sess)


# ---------- Transactional decorator ----------

def mongo_session(
        *,
        error_message: str = DEFAULT_ERR,
        pass_session_as: Optional[str] = "session",  # None = never inject
        transactional: bool = True,
        read_concern: Optional[ReadConcern] = None,
        write_concern: Optional[WriteConcern] = None,
):
    """
    Run a function inside a MongoDB transaction (outermost layer only).
    - Starts TX at depth==0 if transactional=True; commits on success, aborts on error.
    - Injects session as `pass_session_as` (default "session").
    - Auto-sends Discord warning via config.send_warning() with harvested IDs + recent DB ops.
    """
    rc = read_concern or getattr(config, "default_read_concern", ReadConcern("local"))
    wc = write_concern or getattr(config, "default_write_concern", WriteConcern(w="majority"))

    def decorator(fn: Callable):
        sig = inspect.signature(fn)
        has_var_kw = any(p.kind == p.VAR_KEYWORD for p in sig.parameters.values())
        accepts_session = pass_session_as is not None and (pass_session_as in sig.parameters or has_var_kw)

        @wraps(fn)
        async def wrapper(*args, **kwargs):
            # If caller provided a session, don't manage lifecycle
            if accepts_session and pass_session_as in kwargs and kwargs[pass_session_as] is not None:
                return await fn(*args, **kwargs)

            existing_session = _ctx_session.get()
            depth = _ctx_depth.get()

            created_session = False
            started_tx = False
            session = existing_session
            success = False  # pessimistic

            # Prepare auto-context + reset ops log for this call
            outer_meta = _ctx_meta.get() or {}
            call_meta = _collect_auto_context(sig, args, kwargs)
            merged_meta = {**outer_meta, **call_meta}
            token_meta = _ctx_meta.set(merged_meta)
            token_ops = _ctx_ops.set([])

            try:
                # Create & bind session if none exists
                if session is None:
                    session = await config.db_session.start_session()  # Motor: awaitable
                    await session.__aenter__()  # enter session ctx
                    config.db_start_session(session)  # bind to config (no TX here)
                    created_session = True
                    _ctx_session.set(session)

                # Only the outermost layer controls transaction lifecycle
                if transactional and depth == 0 and not session.in_transaction:
                    # Motor: start_transaction() is NOT awaitable
                    session.start_transaction(read_concern=rc, write_concern=wc)
                    started_tx = True

                _ctx_depth.set(depth + 1)

                if accepts_session and pass_session_as not in kwargs:
                    kwargs[pass_session_as] = session

                # Execute wrapped function
                result = await fn(*args, **kwargs)
                success = True
                return result

            except HTTPException as e:
                logger.debug("HTTPException in mongo_session: %s", getattr(e, "detail", e))
                ops = _ctx_ops.get() or []
                config.send_warning(_format_exc_for_warning("HTTPException in DB tx", e, _ctx_meta.get() or {}, ops))
                raise

            except DuplicateKeyError as e:
                logger.exception("Duplicate key error in mongo_session")
                ops = _ctx_ops.get() or []
                config.send_warning(_format_exc_for_warning("DuplicateKeyError in DB tx", e, _ctx_meta.get() or {}, ops))
                raise HTTPException(status_code=409, detail="Duplicate key") from e

            except (PyMongoError, ValueError, RuntimeError, Exception) as e:
                logger.exception("Unhandled error in mongo_session")
                ops = _ctx_ops.get() or []
                config.send_warning(_format_exc_for_warning("Unhandled error in DB tx", e, _ctx_meta.get() or {}, ops))
                if DEBUG:
                    raise HTTPException(status_code=500, detail=str(e)) from e
                raise HTTPException(status_code=500, detail=error_message) from e

            finally:
                # Outermost scope decides commit/abort
                try:
                    if started_tx:
                        if success:
                            try:
                                await session.commit_transaction()
                            except Exception as commit_err:
                                logger.exception("Transaction commit failed; aborting.")
                                ops = _ctx_ops.get() or []
                                config.send_warning(_format_exc_for_warning("Commit failed; aborting", commit_err, _ctx_meta.get() or {}, ops))
                                try:
                                    if session.in_transaction:
                                        await session.abort_transaction()
                                except Exception as abort_err:
                                    logger.exception("Abort after failed commit also failed.")
                                    config.send_warning(_format_exc_for_warning("Abort after failed commit failed", abort_err, _ctx_meta.get() or {}, ops))
                                raise
                        else:
                            try:
                                if session.in_transaction:
                                    await session.abort_transaction()
                            except Exception as abort_err:
                                logger.exception("Abort failed after error.")
                                ops = _ctx_ops.get() or []
                                config.send_warning(_format_exc_for_warning("Abort after error failed", abort_err, _ctx_meta.get() or {}, ops))
                finally:
                    # Decrement nesting depth and close session if we created it
                    _ctx_depth.set(max(0, _ctx_depth.get() - 1))
                    if created_session:
                        try:
                            await config.db_end_session()
                        finally:
                            try:
                                await session.__aexit__(None, None, None)
                            finally:
                                _ctx_session.set(None)
                    # restore previous meta/ops
                    _ctx_meta.reset(token_meta)
                    _ctx_ops.reset(token_ops)

        return wrapper

    return decorator


def mongo_ro(*, pass_session_as: Optional[str] = "session"):
    """Read-only wrapper: no transaction started; still injects session if needed."""
    return mongo_session(
        error_message=DEFAULT_ERR,
        pass_session_as=pass_session_as,
        transactional=False,
    )

import asyncio
import logging
from enum import Enum
from typing import Callable, Dict, Any, Tuple
from pydantic import BaseModel

logger = logging.getLogger("tools.registry")

class FailureClass(Enum):
    TRANSIENT = "transient"      # Network/DB connection timeout -> Code retry[cite: 2]
    EMPTY_DATA = "empty_data"    # 0 rows returned -> Graph re-plan[cite: 2]
    SYNTAX_ERROR = "syntax_error"# Invalid SQL / Bad params -> Graph re-plan[cite: 2]

RETRY_BACKOFF = (1, 2, 4)  # Exponential backoff in seconds[cite: 2]

class ToolRegistry:
    def __init__(self):
        self._tools: Dict[str, Tuple[Callable, Any]] = {}

    def register(self, name: str, args_schema: Any):
        def decorator(fn: Callable):
            self._tools[name] = (fn, args_schema)
            return fn
        return decorator

    def get_schemas(self) -> list:
        schemas = []
        for name, (fn, schema) in self._tools.items():
            schemas.append({
                "name": name,
                "description": fn.__doc__,
                "parameters": schema.model_json_schema()
            })
        return schemas

    async def execute(self, name: str, args: Dict[str, Any], db: Any) -> Dict[str, Any]:
        if name not in self._tools:
            return {
                "error": True,
                "failure_class": FailureClass.SYNTAX_ERROR.value,
                "detail": f"Tool '{name}' is not registered."
            }

        fn, schema = self._tools[name]

        try:
            validated_args = schema(**args)
        except Exception as e:
            return {
                "error": True,
                "failure_class": FailureClass.SYNTAX_ERROR.value,
                "detail": f"Argument validation error: {str(e)}"
            }

        # Code-Level Transient Retry Loop[cite: 2]
        for attempt, delay in enumerate((0, *RETRY_BACKOFF)):
            if delay > 0:
                logger.warning(f"Retrying tool '{name}' (Attempt {attempt + 1}) after {delay}s...")
                await asyncio.sleep(delay)

            try:
                result = await fn(db, **validated_args.model_dump())
                
                if isinstance(result, list) and len(result) == 0:
                    return {
                        "error": False,
                        "data_status": "empty",
                        "detail": f"Query returned 0 rows.",
                        "result": []
                    }

                return {
                    "error": False,
                    "data_status": "success",
                    "result": result
                }

            except Exception as e:
                err_msg = str(e)
                logger.error(f"Execution error on tool '{name}' (Attempt {attempt + 1}): {err_msg}")
                
                # If SQL syntax/missing column error, return immediately for Graph re-planning[cite: 2]
                if "syntax error" in err_msg.lower() or "does not exist" in err_msg.lower():
                    return {
                        "error": True,
                        "failure_class": FailureClass.SYNTAX_ERROR.value,
                        "detail": f"Database SQL Error: {err_msg}"
                    }

                if attempt == len(RETRY_BACKOFF):
                    return {
                        "error": True,
                        "failure_class": FailureClass.TRANSIENT.value,
                        "detail": f"Database operation failed after retries: {err_msg}"
                    }

registry = ToolRegistry()
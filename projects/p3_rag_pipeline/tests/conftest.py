"""
Conftest: wraps async test methods to run via asyncio.run().
Works with pytest 9.x without pytest-asyncio.
"""
import asyncio
import functools


def pytest_collection_modifyitems(items):
    """Auto-wrap async test callables with asyncio.run()."""
    for item in items:
        # item.obj is the actual callable (the method/function)
        if asyncio.iscoroutinefunction(item.obj):
            original = item.obj

            @functools.wraps(original)
            def sync_wrapper(*args, _orig=original, **kwargs):
                return asyncio.run(_orig(*args, **kwargs))

            item.obj = sync_wrapper

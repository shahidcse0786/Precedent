from app.groq_runner import build_diff_context
from app.diff_parser import parse_diff, get_changed_paths


sample_diff = """diff --git a/app/routers/orders.py b/app/routers/orders.py
index 1234567..abcdefg 100644
--- a/app/routers/orders.py
+++ b/app/routers/orders.py
@@ -1,4 +1,5 @@
-import requests
+import httpx
+
+async def reserve_order():
+    async with httpx.AsyncClient() as client:
+        await client.post("https://example.com")
"""

result = parse_diff(sample_diff)

print("Parsed diff:")
print(result)

print("\nChanged paths:")
print(get_changed_paths(sample_diff))

assert result["changed_file_count"] == 1
assert result["total_additions"] == 5
assert result["total_deletions"] == 1
assert get_changed_paths(sample_diff) == ["app/routers/orders.py"]

print("\nAll diff parser tests passed!")
print("\nTesting Groq diff context helper...")

context = build_diff_context(sample_diff)

print(context)

assert context["changed_file_count"] == 1
assert context["changed_paths"] == ["app/routers/orders.py"]
assert context["total_additions"] == 5
assert context["total_deletions"] == 1

print("\nDiff context integration passed!")
import inspect

from agent.performance_analyzer import analyze_case

print("=" * 75)
print("PERFORMANCE ANALYZER INTERFACE")
print("=" * 75)

print("Function signature:")
print(inspect.signature(analyze_case))

print("\nFunction source:")
print(inspect.getsource(analyze_case))
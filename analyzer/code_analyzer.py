
import ast


def analyze_python_code(code):
    result = ""

    tree = ast.parse(code)
    lines = code.splitlines()

    # Helper: Traverse one function without entering nested scopes
    def walk_current_scope(scope):
        stack = list(reversed(scope.body))

        while stack:
            current = stack.pop()

            if isinstance(
                current,
                (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda, ast.ClassDef)
            ):
                continue

            yield current

            children = list(ast.iter_child_nodes(current))
            stack.extend(reversed(children))

    # 1. Function length detection
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            function_length = node.end_lineno - node.lineno + 1

            if function_length > 20:
                result += (
                    f"\nWarning: Function '{node.name}' is too long "
                    f"({function_length} lines)."
                )

    # 2. Code complexity detection
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            complexity = 1

            for child in walk_current_scope(node):
                if isinstance(child, (ast.If, ast.For, ast.While)):
                    complexity += 1

            if complexity > 5:
                result += (
                    f"\nWarning: Function '{node.name}' has high "
                    f"code complexity ({complexity})."
                )

    # 3. Nested loop detection
    nested_loop_lines = set()

    for node in ast.walk(tree):
        if isinstance(node, (ast.For, ast.While, ast.AsyncFor)):
            for child in ast.walk(node):
                if child is not node and isinstance(
                    child, (ast.For, ast.While, ast.AsyncFor)
                ):
                    nested_loop_lines.add(child.lineno)

    for line_number in sorted(nested_loop_lines):
        result += f"\nWarning: Nested loop found on line {line_number}."

    # 4. Function parameter detection
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            parameter_count = (
                len(node.args.posonlyargs)
                + len(node.args.args)
                + len(node.args.kwonlyargs)
                + (1 if node.args.vararg else 0)
                + (1 if node.args.kwarg else 0)
            )

            if parameter_count > 5:
                result += (
                    f"\nWarning: Function '{node.name}' has too many "
                    f"parameters ({parameter_count})."
                )

    # 5. Debug print detection
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            if isinstance(node.func, ast.Name) and node.func.id == "print":
                result += (
                    f"\nWarning: Debug print statement found "
                    f"on line {node.lineno}."
                )

    # 6. Line length detection
    for line_number, line in enumerate(lines, start=1):
        if len(line) > 79:
            result += f"\nWarning: Line {line_number} is too long."

    # 7. Trailing whitespace detection
    for line_number, line in enumerate(lines, start=1):
        if line.rstrip() != line:
            result += (
                f"\nWarning: Line {line_number} has trailing whitespace."
            )

    # 8. TODO and FIXME detection
    for line_number, line in enumerate(lines, start=1):
        if "TODO" in line:
            result += f"\nWarning: TODO comment found on line {line_number}."

        if "FIXME" in line:
            result += f"\nWarning: FIXME comment found on line {line_number}."

    # 9. Find used variable names
    used_names = {
        node.id
        for node in ast.walk(tree)
        if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load)
    }

    # 10. Unused import detection
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                name = alias.asname or alias.name.split(".")[0]

                if name not in used_names:
                    result += f"\nWarning: Unused import '{name}'."

        elif isinstance(node, ast.ImportFrom):
            for alias in node.names:
                name = alias.asname or alias.name

                if name != "*" and name not in used_names:
                    result += f"\nWarning: Unused import '{name}'."

    # 11. Unused variable detection
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            assigned_names = set()
            function_used_names = set()

            for child in walk_current_scope(node):
                if isinstance(child, ast.Name):
                    if isinstance(child.ctx, ast.Store):
                        assigned_names.add(child.id)

                    elif isinstance(child.ctx, ast.Load):
                        function_used_names.add(child.id)

            for variable in assigned_names:
                if variable not in function_used_names:
                    result += (
                        f"\nWarning: Variable '{variable}' in function "
                        f"'{node.name}' is assigned but never used."
                    )

    # 12. Magic number detection
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant):
            if type(node.value) in (int, float):
                if node.value not in (0, 1):
                    result += (
                        f"\nWarning: Magic number '{node.value}' "
                        f"found on line {node.lineno}."
                    )

    # 13. Duplicate code detection
    seen_lines = {}

    for line_number, line in enumerate(lines, start=1):
        line = line.strip()

        if line:
            if line in seen_lines:
                result += (
                    f"\nWarning: Duplicate code found on line {line_number}."
                )
            else:
                seen_lines[line] = line_number

    # 14. Empty function detection
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            if len(node.body) == 1 and isinstance(node.body[0], ast.Pass):
                result += f"\nWarning: Function '{node.name}' is empty."

    # 15. Missing docstring detection
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            if ast.get_docstring(node) is None:
                result += (
                    f"\nWarning: Function '{node.name}' has no docstring."
                )

    # 16. Unused function parameter detection
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            used_parameters = set()

            for child in walk_current_scope(node):
                if isinstance(child, ast.Name):
                    if isinstance(child.ctx, ast.Load):
                        used_parameters.add(child.id)

            parameters = (
                node.args.posonlyargs
                + node.args.args
                + node.args.kwonlyargs
            )

            if node.args.vararg:
                parameters.append(node.args.vararg)

            if node.args.kwarg:
                parameters.append(node.args.kwarg)

            for parameter in parameters:
                if parameter.arg not in used_parameters:
                    result += (
                        f"\nWarning: Parameter '{parameter.arg}' in "
                        f"function '{node.name}' is never used."
                    )

    # 17. Nested function detection
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            for child in node.body:
                if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    result += (
                        f"\nWarning: Nested function '{child.name}' found."
                    )

    # 18. Bare except detection
    for node in ast.walk(tree):
        if isinstance(node, ast.ExceptHandler):
            if node.type is None:
                result += (
                    f"\nWarning: Bare except detected on line "
                    f"{node.lineno}. Specify an exception type."
                )

    # 19. Eval usage detection
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            if isinstance(node.func, ast.Name) and node.func.id == "eval":
                result += (
                    f"\nWarning: Use of eval() detected on line "
                    f"{node.lineno}. Avoid using eval() with untrusted input."
                )

    # 20. Exec usage detection
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            if isinstance(node.func, ast.Name) and node.func.id == "exec":
                result += (
                    f"\nWarning: Use of exec() detected on line "
                    f"{node.lineno}. Avoid using exec() with untrusted input."
                )

    # 21. Mutable default argument detection
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            defaults = list(node.args.defaults) + [
                default
                for default in node.args.kw_defaults
                if default is not None
            ]

            for default in defaults:
                if isinstance(default, (ast.List, ast.Dict, ast.Set)):
                    result += (
                        f"\nWarning: Function '{node.name}' has "
                        f"a mutable default argument."
                    )

    # 22. Unused private function detection
    defined_functions = set()
    called_functions = set()

    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            defined_functions.add(node.name)

        elif isinstance(node, ast.Call):
            if isinstance(node.func, ast.Name):
                called_functions.add(node.func.id)

    for function in defined_functions:
        if function.startswith("_") and function not in called_functions:
            result += (
                f"\nWarning: Private function '{function}' is "
                f"defined but never called."
            )

    # 23. Excessive return detection
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            return_count = sum(
                1
                for child in walk_current_scope(node)
                if isinstance(child, ast.Return)
            )

            if return_count > 3:
                result += (
                    f"\nWarning: Function '{node.name}' has too many "
                    f"return statements ({return_count})."
                )

    # 24. None comparison detection
    for node in ast.walk(tree):
        if isinstance(node, ast.Compare):
            values = [node.left] + node.comparators

            for index, operator in enumerate(node.ops):
                left = values[index]
                right = values[index + 1]

                if isinstance(operator, (ast.Eq, ast.NotEq)):
                    left_is_none = (
                        isinstance(left, ast.Constant)
                        and left.value is None
                    )

                    right_is_none = (
                        isinstance(right, ast.Constant)
                        and right.value is None
                    )

                    if left_is_none or right_is_none:
                        result += (
                            f"\nWarning: Use 'is None' or 'is not None' "
                            f"instead of equality comparison on line "
                            f"{node.lineno}."
                        )
                        break

    if not result:
        result = "No issues found!"

    return result

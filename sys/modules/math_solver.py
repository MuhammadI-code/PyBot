import ast
import math
import operator
import re


_BINARY_OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
}
_UNARY_OPERATORS = {
    ast.UAdd: operator.pos,
    ast.USub: operator.neg,
}
_FUNCTIONS = {
    "abs": abs,
    "sqrt": math.sqrt,
}
_MATH_WORDS = {
    "plus": "+",
    "minus": "-",
    "times": "*",
    "multiplied by": "*",
    "divided by": "/",
}
_PREFIXES = ("what is", "calculate", "compute", "solve", "evaluate", "answer")


def _extract_expression(prompt):
    if len(prompt) > 200:
        return None

    expression = prompt.lower().strip()
    for prefix in _PREFIXES:
        if expression.startswith(prefix):
            expression = expression[len(prefix):].strip()
            break

    expression = re.sub(
        r"\b(?:the value of|in python|python|math|please|equals?|answer)\b",
        " ",
        expression,
    )
    for phrase, symbol in _MATH_WORDS.items():
        expression = re.sub(r"\b" + re.escape(phrase) + r"\b", symbol, expression)

    expression = expression.replace("^", "**").strip().rstrip("?.!= ")
    if not re.search(r"\d\s*(?:[+\-*/%]|\*\*)|[+\-*/%]\s*\d", expression):
        if not re.search(r"\b(?:abs|sqrt)\s*\(", expression):
            return None
    if not re.fullmatch(r"[0-9a-z\s.()+\-*/%]*", expression):
        return None
    return expression


def _evaluate(node, remaining_nodes):
    remaining_nodes[0] -= 1
    if remaining_nodes[0] < 0:
        raise ValueError("That expression is too complicated.")

    if isinstance(node, ast.Expression):
        return _evaluate(node.body, remaining_nodes)
    if isinstance(node, ast.Constant) and type(node.value) in (int, float):
        value = node.value
        if isinstance(value, float) and not math.isfinite(value):
            raise ValueError("Please use finite numbers.")
        return value
    if isinstance(node, ast.UnaryOp) and type(node.op) in _UNARY_OPERATORS:
        return _UNARY_OPERATORS[type(node.op)](_evaluate(node.operand, remaining_nodes))
    if isinstance(node, ast.BinOp) and type(node.op) in _BINARY_OPERATORS:
        left = _evaluate(node.left, remaining_nodes)
        right = _evaluate(node.right, remaining_nodes)
        if isinstance(node.op, ast.Pow) and abs(right) > 100:
            raise ValueError("The exponent must be between -100 and 100.")
        result = _BINARY_OPERATORS[type(node.op)](left, right)
        if type(result) not in (int, float):
            raise ValueError("That expression does not produce a real number.")
        if isinstance(result, int) and result.bit_length() > 4096:
            raise ValueError("That result is too large to calculate.")
        if isinstance(result, float) and not math.isfinite(result):
            raise ValueError("That result is outside the supported numeric range.")
        return result
    if (
        isinstance(node, ast.Call)
        and isinstance(node.func, ast.Name)
        and node.func.id in _FUNCTIONS
        and len(node.args) == 1
        and not node.keywords
    ):
        return _FUNCTIONS[node.func.id](_evaluate(node.args[0], remaining_nodes))
    raise ValueError("I can only calculate numbers with basic arithmetic operators.")


def solve_math_prompt(prompt):
    percent_match = re.fullmatch(
        r"(?:what is|calculate|compute|solve)?\s*(\d+(?:\.\d+)?)\s*(?:%|percent)\s+of\s+(\d+(?:\.\d+)?)\??",
        prompt.strip(),
    )
    if percent_match:
        percent, value = (float(part) for part in percent_match.groups())
        result = percent * value / 100
        if result.is_integer():
            result = int(result)
        return f"The answer is {result}."

    expression = _extract_expression(prompt)
    if expression is None:
        return None

    try:
        tree = ast.parse(expression, mode="eval")
        result = _evaluate(tree, [40])
    except SyntaxError:
        return "I couldn't parse that arithmetic expression."
    except ZeroDivisionError:
        return "You can't divide by zero."
    except OverflowError:
        return "That result is too large to calculate."
    except ValueError as error:
        return str(error)

    if isinstance(result, float) and result.is_integer():
        result = int(result)
    return f"The answer is {result}."

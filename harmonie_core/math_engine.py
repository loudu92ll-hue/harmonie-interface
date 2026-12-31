"""Résolution locale de calculs mathématiques simples et vérifiables."""
import ast
import operator
import re
import time
from typing import Optional, Dict, Any, Tuple


class MathEngine:
    """Calcule localement les expressions supportées, sans appel à un modèle."""

    _BINOPS = {
        ast.Add: operator.add,
        ast.Sub: operator.sub,
        ast.Mult: operator.mul,
        ast.Div: operator.truediv,
        ast.Pow: operator.pow,
    }
    _UNARYOPS = {ast.UAdd: operator.pos, ast.USub: operator.neg}

    @staticmethod
    def _format_number(value: float) -> str:
        if abs(value - round(value)) < 1e-9:
            return str(int(round(value)))
        return f"{value:.6f}".rstrip("0").rstrip(".")

    @staticmethod
    def _normalize_expression(text: str) -> str:
        text = text.strip().lower()
        text = text.replace("×", "*").replace("÷", "/")
        text = text.replace("−", "-").replace("–", "-").replace("—", "-")
        text = text.replace(",", ".").replace("^", "**")
        text = re.sub(r"(?<=\d)\s*x\b", "*x", text)
        return re.sub(r"\s+", "", text)

    def _eval_arithmetic(self, node: ast.AST) -> float:
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
            return float(node.value)
        if isinstance(node, ast.BinOp) and type(node.op) in self._BINOPS:
            left = self._eval_arithmetic(node.left)
            right = self._eval_arithmetic(node.right)
            if isinstance(node.op, ast.Pow) and abs(right) > 100:
                raise ValueError("Exposant trop grand")
            return self._BINOPS[type(node.op)](left, right)
        if isinstance(node, ast.UnaryOp) and type(node.op) in self._UNARYOPS:
            return self._UNARYOPS[type(node.op)](self._eval_arithmetic(node.operand))
        raise ValueError("Expression non supportée")

    def _eval_linear(self, node: ast.AST) -> Tuple[float, float]:
        if isinstance(node, ast.Expression):
            return self._eval_linear(node.body)
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
            return float(node.value), 0.0
        if isinstance(node, ast.Name) and node.id.lower() == "x":
            return 0.0, 1.0
        if isinstance(node, ast.UnaryOp) and type(node.op) in self._UNARYOPS:
            constant, coefficient = self._eval_linear(node.operand)
            if isinstance(node.op, ast.USub):
                return -constant, -coefficient
            return constant, coefficient
        if isinstance(node, ast.BinOp):
            left_constant, left_coefficient = self._eval_linear(node.left)
            right_constant, right_coefficient = self._eval_linear(node.right)
            if isinstance(node.op, ast.Add):
                return left_constant + right_constant, left_coefficient + right_coefficient
            if isinstance(node.op, ast.Sub):
                return left_constant - right_constant, left_coefficient - right_coefficient
            if isinstance(node.op, ast.Mult):
                if left_coefficient == 0:
                    return left_constant * right_constant, left_constant * right_coefficient
                if right_coefficient == 0:
                    return right_constant * left_constant, right_constant * left_coefficient
                raise ValueError("Équation non linéaire")
            if isinstance(node.op, ast.Div):
                if right_coefficient != 0 or right_constant == 0:
                    raise ValueError("Division non linéaire")
                return left_constant / right_constant, left_coefficient / right_constant
            if isinstance(node.op, ast.Pow):
                if right_coefficient == 0 and abs(right_constant) > 100:
                    raise ValueError("Exposant trop grand")
                if right_coefficient == 0 and left_coefficient == 0:
                    return left_constant ** right_constant, 0.0
                if right_coefficient == 0 and right_constant == 1:
                    return left_constant, left_coefficient
                raise ValueError("Puissance non supportée")
        raise ValueError("Expression non supportée")

    def _parse(self, expression: str) -> ast.AST:
        if len(expression) > 200:
            raise ValueError("Expression trop longue")
        return ast.parse(expression, mode="eval").body

    def _extract_equation(self, question: str) -> Optional[str]:
        if "=" not in question or "x" not in question.lower():
            return None
        candidate = question.rsplit(":", 1)[-1]
        match = re.search(r"[0-9xX\s+\-*/().^=,]+", candidate)
        if not match:
            return None
        equation = match.group(0).strip(" ?.!")
        if equation.count("=") != 1:
            return None
        return equation

    def _solve_linear(self, equation: str) -> Optional[Dict[str, Any]]:
        left_expression, right_expression = equation.split("=", 1)
        left_expression = self._normalize_expression(left_expression)
        right_expression = self._normalize_expression(right_expression)
        left_constant, left_coefficient = self._eval_linear(self._parse(left_expression))
        right_constant, right_coefficient = self._eval_linear(self._parse(right_expression))
        coefficient = left_coefficient - right_coefficient
        constant = right_constant - left_constant
        if abs(coefficient) < 1e-12:
            if abs(constant) < 1e-12:
                return {"response": "L’équation est vérifiée pour toute valeur de x.", "method": "linear_equation"}
            return {"response": "L’équation n’a pas de solution.", "method": "linear_equation"}
        solution = constant / coefficient
        formatted = self._format_number(solution)
        if abs(coefficient - 1) < 1e-12:
            coefficient_text = ""
        elif abs(coefficient + 1) < 1e-12:
            coefficient_text = "-"
        else:
            coefficient_text = self._format_number(coefficient)
        response = f"{coefficient_text}x = {self._format_number(constant)} → x = {formatted}."
        return {"response": response, "method": "linear_equation", "solution": solution}

    def _solve_arithmetic(self, question: str) -> Optional[Dict[str, Any]]:
        lower = question.lower()
        if not any(word in lower for word in ["calcule", "calculer", "résolue", "resous", "résous"]):
            return None
        candidate = question.rsplit(":", 1)[-1]
        match = re.search(r"[0-9\s+\-*/().^,]+", candidate)
        if not match:
            return None
        expression = match.group(0).strip(" ?.!")
        if not expression or "=" in expression:
            return None
        normalized = self._normalize_expression(expression)
        result = self._eval_arithmetic(self._parse(normalized))
        formatted = self._format_number(result)
        return {
            "response": f"{expression} = {formatted}.",
            "method": "arithmetic",
            "solution": result,
        }

    def _solve_sequence(self, question: str) -> Optional[Dict[str, Any]]:
        lower = question.lower()
        if not any(word in lower for word in ["prochain nombre", "séquence", "sequence"]):
            return None
        candidate = question.rsplit(":", 1)[-1]
        numbers = re.findall(r"-?\d+(?:[.,]\d+)?", candidate)
        if len(numbers) < 3:
            return None
        values = [float(number.replace(",", ".")) for number in numbers]
        if all(value != 0 for value in values[:-1]):
            ratios = [values[index + 1] / values[index] for index in range(len(values) - 1)]
            if all(abs(ratio - ratios[0]) < 1e-9 for ratio in ratios):
                next_value = values[-1] * ratios[0]
                return {
                    "response": f"Le prochain nombre est {self._format_number(next_value)} (ratio ×{self._format_number(ratios[0])}).",
                    "method": "geometric_sequence",
                    "solution": next_value,
                }
        differences = [values[index + 1] - values[index] for index in range(len(values) - 1)]
        if all(abs(difference - differences[0]) < 1e-9 for difference in differences):
            next_value = values[-1] + differences[0]
            return {
                "response": f"Le prochain nombre est {self._format_number(next_value)} (différence {self._format_number(differences[0])}).",
                "method": "arithmetic_sequence",
                "solution": next_value,
            }
        return None

    def _solve_conversion(self, question: str) -> Optional[Dict[str, Any]]:
        lower = question.lower()
        if "combien" not in lower:
            return None
        if "secondes" in lower and "heure" in lower:
            return {"response": "1 heure = 60 × 60 = 3600 secondes.", "method": "time_conversion", "solution": 3600}
        if "minutes" in lower and "heure" in lower:
            return {"response": "1 heure = 60 minutes.", "method": "time_conversion", "solution": 60}
        return None

    def solve(self, question: str) -> Optional[Dict[str, Any]]:
        start = time.time()
        try:
            result = None
            equation = self._extract_equation(question)
            if equation:
                result = self._solve_linear(equation)
            if result is None:
                result = self._solve_conversion(question)
            if result is None:
                result = self._solve_sequence(question)
            if result is None:
                result = self._solve_arithmetic(question)
            if result is not None:
                result["status"] = "ok"
                result["local"] = True
                result["elapsed_s"] = round(time.time() - start, 4)
            return result
        except (ValueError, SyntaxError, ZeroDivisionError, OverflowError, TypeError):
            return None


if __name__ == "__main__":
    engine = MathEngine()
    for question in [
        "Résolue l'équation : 2x + 5 = 15",
        "Calcule 2 + 3 * 4",
        "Quel est le prochain nombre : 2, 4, 8, 16, ?",
        "Combien de secondes dans une heure ?",
    ]:
        print(question, "→", engine.solve(question))

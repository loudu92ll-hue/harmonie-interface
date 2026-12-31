"""Tests des garde-fous pour le code Python généré."""
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from harmonie_core.code_guard import validate_python_code
from harmonie_core import code_generator


class CodeGuardTests(unittest.TestCase):
    def test_valid_code(self):
        result = validate_python_code("def add(a, b):\n    return a + b")
        self.assertTrue(result["valid"])

    def test_syntax_error(self):
        result = validate_python_code("def broken(:")
        self.assertFalse(result["valid"])

    def test_dangerous_import(self):
        result = validate_python_code("import subprocess")
        self.assertFalse(result["valid"])
        self.assertIn("Import non autorisé", result["error"])

    def test_dangerous_call(self):
        result = validate_python_code("eval('1 + 1')")
        self.assertFalse(result["valid"])
        self.assertIn("Appel non autorisé", result["error"])

    def test_generator_rejects_dangerous_code(self):
        with patch.object(
            code_generator,
            "generate_complex",
            return_value={"status": "ok", "response": "import os\nos.system('echo test')"},
        ):
            result = code_generator.generate_code("exécute une commande")
            self.assertEqual(result["status"], "error")
            self.assertIn("Import non autorisé", result["error"])

    def test_generator_accepts_valid_code(self):
        with patch.object(
            code_generator,
            "generate_complex",
            return_value={"status": "ok", "response": "def add(a, b):\n    return a + b"},
        ):
            result = code_generator.generate_code("additionne deux nombres")
            self.assertEqual(result["status"], "ok")
            self.assertTrue(result["validation"]["valid"])


if __name__ == "__main__":
    unittest.main()

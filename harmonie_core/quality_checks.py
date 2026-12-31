"""Indicateurs de qualité pour le flux vidéo et l’architecture du code."""
import ast
from typing import Any, Dict, List, Optional


def video_stream_metrics(
    timestamps: List[float],
    memory_bytes: Optional[List[int]] = None,
    expected_fps: float = 30.0,
    memory_limit_bytes: int = 150 * 1024 * 1024,
) -> Dict[str, Any]:
    if len(timestamps) < 2:
        return {"fps": 0.0, "anomalies": ["flux_insuffisant"], "dropped_frames": 0, "jitter_s": 0.0}
    intervals = [later - earlier for earlier, later in zip(timestamps, timestamps[1:]) if later > earlier]
    duration = timestamps[-1] - timestamps[0]
    fps = (len(timestamps) - 1) / duration if duration > 0 else 0.0
    threshold = 1.5 / expected_fps if expected_fps else 0.0
    dropped = sum(1 for interval in intervals if interval > threshold)
    jitter = max(intervals) - min(intervals) if intervals else 0.0
    memory_peak = max(memory_bytes) if memory_bytes else None
    anomalies = []
    if fps < expected_fps * 0.8:
        anomalies.append("fps_insuffisant")
    if dropped:
        anomalies.append("images_perdues")
    if jitter > 0.05:
        anomalies.append("jitter")
    if memory_peak is not None and memory_peak > memory_limit_bytes:
        anomalies.append("memoire")
    return {
        "fps": round(fps, 3),
        "dropped_frames": dropped,
        "jitter_s": round(jitter, 4),
        "memory_peak_bytes": memory_peak,
        "anomalies": anomalies,
    }


def detect_code_architecture_issues(code: str) -> List[str]:
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return ["syntaxe_invalide"]
    issues = []
    function_names = [
        node.name
        for node in ast.walk(tree)
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
    ]
    if len(function_names) != len(set(function_names)):
        issues.append("fonctions_dupliquees")
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in {"eval", "exec"}:
            issues.append("execution_dynamique")
            break
    return issues

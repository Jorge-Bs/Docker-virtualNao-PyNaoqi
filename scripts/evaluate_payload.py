#!/usr/bin/env python3
import argparse
import csv
import json
import math
import re
import sys
from pathlib import Path

PAYLOADS = ("small", "medium", "large")
METRICS = ("latency_mean_ms", "latency_p95_ms", "jitter_ms")
METRIC_LINE = re.compile(r"^METRICS_JSON:\s*(\{.*\})\s*$")


def read_log(path, errors):
    try:
        return Path(path).read_text(encoding="utf-8")
    except OSError as exc:
        errors.append("No se pudo leer el log {}: {}".format(path, exc))
        return ""


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--publisher-log", required=True)
    parser.add_argument("--subscriber-log", required=True)
    parser.add_argument("--thresholds", required=True)
    parser.add_argument("--json-out", required=True)
    parser.add_argument("--csv-out", required=True)
    parser.add_argument("--summary", required=True)
    args = parser.parse_args()

    errors = []
    publisher_log = read_log(args.publisher_log, errors)
    subscriber_log = read_log(args.subscriber_log, errors)

    try:
        config = json.loads(Path(args.thresholds).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print("No se pudo cargar la configuración de umbrales: {}".format(exc),
              file=sys.stderr)
        return 1

    required_samples = config.get("minimum_samples")
    thresholds = config.get("payloads", {})
    if not isinstance(required_samples, int) or required_samples < 2:
        print("minimum_samples debe ser un entero >= 2", file=sys.stderr)
        return 1

    if "Conectado a ALMemory en 127.0.0.1:9559" not in subscriber_log:
        errors.append("El suscriptor no confirmó conexión con ALMemory")

    for payload in PAYLOADS:
        key = "example/payload/{}".format(payload)
        if "[PUBLISHED] {}".format(key) not in publisher_log:
            errors.append("No se encontró publicación para payload {}".format(payload))
        if "[SUSCRIBED] {}".format(key) not in subscriber_log:
            errors.append("No se encontró recepción para payload {}".format(payload))

    records = {}
    for line in subscriber_log.splitlines():
        match = METRIC_LINE.match(line)
        if not match:
            continue
        try:
            record = json.loads(match.group(1))
        except json.JSONDecodeError:
            errors.append("Hay una línea METRICS_JSON inválida")
            continue

        payload = record.get("payload")
        if payload not in PAYLOADS or payload in records:
            errors.append("Payload desconocido o métricas duplicadas")
            continue
        records[payload] = record

    results = []
    for payload in PAYLOADS:
        record = records.get(payload)
        if record is None:
            errors.append("Faltan métricas para payload {}".format(payload))
            continue

        samples = record.get("samples")
        if not isinstance(samples, int) or samples < required_samples:
            errors.append("Muestras insuficientes para payload {}".format(payload))
            continue

        payload_thresholds = thresholds.get(payload, {})
        for metric in METRICS:
            value = record.get(metric)
            bounds = payload_thresholds.get(metric, {})
            warning = bounds.get("warning")
            critical = bounds.get("critical")

            valid_value = (
                isinstance(value, (int, float))
                and not isinstance(value, bool)
                and math.isfinite(value)
                and value >= 0
            )
            valid_bounds = (
                isinstance(warning, (int, float))
                and isinstance(critical, (int, float))
                and warning >= 0
                and critical > warning
            )
            if not valid_value or not valid_bounds:
                errors.append("Dato o umbral inválido: {} / {}".format(payload, metric))
                continue

            severity = (
                "error" if value > critical
                else "warning" if value > warning
                else "notice"
            )
            results.append({
                "payload": payload,
                "metric": metric,
                "value": value,
                "warning": warning,
                "critical": critical,
                "severity": severity
            })

    for result in results:
        message = (
            "{} {}: {:.3f} ms; advertencia > {} ms, crítico > {} ms".format(
                result["payload"], result["metric"], result["value"],
                result["warning"], result["critical"]
            )
        )
        print("::{}::{}".format(result["severity"], message))

    functional_status = "FAILED" if errors else "PASSED"
    performance_status = (
        "FAILED" if any(r["severity"] == "error" for r in results)
        else "WARNING" if any(r["severity"] == "warning" for r in results)
        else "PASSED"
    )

    report = {
        "functional_status": functional_status,
        "performance_status": performance_status,
        "errors": errors,
        "results": results
    }
    Path(args.json_out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.json_out).write_text(
        json.dumps(report, indent=2, allow_nan=False) + "\n",
        encoding="utf-8"
    )

    Path(args.csv_out).parent.mkdir(parents=True, exist_ok=True)
    with open(args.csv_out, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=("payload", "metric", "value", "warning", "critical", "severity")
        )
        writer.writeheader()
        writer.writerows(results)

    summary = [
        "### NAOqi Performance Report — Example 06",
        "",
        "- Functional tests: **{}**".format(functional_status),
        "- Performance tests: **{}**".format(performance_status),
        "",
        "| Payload | Métrica | Valor (ms) | Warning | Crítico | Estado |",
        "|---|---|---:|---:|---:|---|"
    ]
    for result in results:
        summary.append(
            "| {payload} | {metric} | {value:.3f} | {warning} | {critical} | {severity} |"
            .format(**result)
        )
    if errors:
        summary.extend(["", "**Errores funcionales o de datos:**"])
        summary.extend("- {}".format(error) for error in errors)

    with open(args.summary, "a", encoding="utf-8") as file:
        file.write("\n".join(summary) + "\n")

    return 1 if errors or performance_status == "FAILED" else 0


if __name__ == "__main__":
    sys.exit(main())
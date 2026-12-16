import argparse
import re

JITTER_WARN_MS = 10.0
JITTER_FAIL_MS = 20.0


def evaluate_status(jitter_ms):
    if jitter_ms >= JITTER_FAIL_MS:
        return "FAIL"
    if jitter_ms >= JITTER_WARN_MS:
        return "WARN"
    return "PASS"


def parse_log_and_generate_report(log_path, output_path):
    connected_almemory = False
    received_samples = False
    payloads = {}

    summary_pattern = re.compile(
        r"example/payload/(small|medium|large)\s*\(tamano=\w+\):\s*"
        r"(\d+)\s+muestras,\s*intervalo_medio=([\d.]+)\s*us,\s*jitter=([\d.]+)\s*us",
        re.IGNORECASE,
    )

    with open(log_path, "r", encoding="utf-8") as file:
        for line in file:
            if "Conectado a ALMemory" in line:
                connected_almemory = True

            if "[SUSCRIBED]" in line and "llegada=" in line:
                received_samples = True

            match = summary_pattern.search(line)
            if match:
                payload_key = match.group(1).capitalize()
                interval_ms = float(match.group(3)) / 1000.0
                jitter_ms = float(match.group(4)) / 1000.0
                status = evaluate_status(jitter_ms)

                payloads[payload_key] = {
                    "latency": f"{interval_ms:.1f} ms",
                    "jitter": f"{jitter_ms:.1f} ms",
                    "status": status,
                }

    functional_status = "PASSED" if (connected_almemory and received_samples) else "FAILED"

    statuses = [p["status"] for p in payloads.values()]
    if not payloads or "FAIL" in statuses:
        performance_status = "FAILED"
    else:
        performance_status = "PASSED"

    report_lines = [
        "NAOqi Performance Report — Example 06",
        f"Functional tests: {functional_status}",
        f"Performance tests: {performance_status}",
        "Payload\tLatencia media\tJitter\tEstado",
    ]

    for name in ["Small", "Medium", "Large"]:
        entry = payloads.get(
            name, {"latency": "N/A", "jitter": "N/A", "status": "FAIL"}
        )
        report_lines.append(
            f"{name}\t{entry['latency']}\t{entry['jitter']}\t{entry['status']}"
        )

    with open(output_path, "w", encoding="utf-8") as out_file:
        out_file.write("\n".join(report_lines) + "\n")

    print(f"Reporte generado en: {output_path}")


def main():
    parser = argparse.ArgumentParser(
        description="Genera el reporte de rendimiento NAOqi a partir de un archivo .log."
    )
    parser.add_argument("log_path", help="Ruta del archivo .log de entrada")
    parser.add_argument(
        "-o",
        "--output",
        default="reporte_naoqi.txt",
        help="Ruta del archivo de salida (por defecto: reporte_naoqi.txt)",
    )
    args = parser.parse_args()

    parse_log_and_generate_report(args.log_path, args.output)


if __name__ == "__main__":
    main()

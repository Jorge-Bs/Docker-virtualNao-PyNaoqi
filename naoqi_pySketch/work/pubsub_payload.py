#!/usr/bin/env python2.7
# -*- coding: utf-8 -*-
"""
Ejemplo 6 de Publish/Subscribe: latencia y jitter con diferentes tamaños de
payload (paquete) en ALMemory.

Este ejemplo muestra el compromiso (trade-off) al cambiar el tamaño del paquete
publicado en ALMemory:
  - payload pequeno (10 B): menor latencia y jitter.
  - payload mediano (100 B): latencia y jitter intermedios.
  - payload grande (1000 B): mayor latencia y jitter.

Se usan tres claves independientes en ALMemory, una por tamano de paquete:
  - example/payload/small
  - example/payload/medium
  - example/payload/large

El publicador escribe un valor (string de longitud conocida) en cada clave.
El suscriptor mide el intervalo de llegada entre mensajes de la misma clave
(latencia relativa) y su desviacion estandar (jitter), agrupado por tamano.

NOTA: ALMemory en NAOqi 2.1 trunca enteros a 32 bits, por lo que no se usan
timestamps absolutos de 64 bits. Se mide el intervalo entre llegadas, que es
robusto frente a esa limitacion.

NOTA: este ejemplo NO tiene accion de GitHub Actions asociada.

Ejecutar suscriptor:
    docker run -d --name pubsub_payload_sub --network host \
        -v $(pwd)/naoqi_pySketch/work:/app \
        -e PYTHONPATH=/app:/naoqi/pynaoqi-python2.7-2.1.4.13-linux64 \
        pynaoqi:test python2.7 /app/pubsub_payload.py sub

Ejecutar publicador:
    docker run --rm --network host \
        -v $(pwd)/naoqi_pySketch/work:/app \
        -e PYTHONPATH=/app:/naoqi/pynaoqi-python2.7-2.1.4.13-linux64 \
        pynaoqi:test python2.7 /app/pubsub_payload.py pub
"""
import sys
import time
import signal
import math

try:
    from naoqi import ALProxy
except ImportError as e:
    print "ERROR: no se pudo importar naoqi: %s" % e
    print "Ejecuta este script dentro del contenedor pynaoqi:test."
    sys.exit(1)

NAO_IP = "127.0.0.1"
NAO_PORT = 9559

# Claves por tamano de payload
KEY_SMALL = "example/payload/small"
KEY_MEDIUM = "example/payload/medium"
KEY_LARGE = "example/payload/large"

# Tamano aproximado de cada payload (en bytes de relleno)
PAD_SMALL = 10
PAD_MEDIUM = 100
PAD_LARGE = 1000

INTERVAL = 1.0    # segundos entre publicaciones de cada clave
SAMPLES = 10      # numero de muestras por clave para calcular jitter

running = [True]


def stop(signum, frame):
    running[0] = False


signal.signal(signal.SIGINT, stop)
signal.signal(signal.SIGTERM, stop)


def now_us():
    """Devuelve el tiempo actual en microsegundos."""
    return int(time.time() * 1e6)


def mean(values):
    if not values:
        return 0.0
    return sum(values) / float(len(values))


def std_dev(values):
    """Desviacion estandar muestral (jitter)."""
    n = len(values)
    if n < 2:
        return 0.0
    m = mean(values)
    var = sum((v - m) ** 2 for v in values) / float(n - 1)
    return math.sqrt(var)


def make_payload(pad_size, counter):
    """Construye un string de longitud aproximadamente pad_size."""
    base = "payload-%06d-" % counter
    padding = "x" * max(0, pad_size - len(base))
    return base + padding


def run_publisher():
    """Publica en cada clave con un payload de tamano diferente."""
    try:
        memory = ALProxy("ALMemory", NAO_IP, NAO_PORT)
        print "Conectado a ALMemory en %s:%d" % (NAO_IP, NAO_PORT)
    except Exception as e:
        print "ERROR: no se pudo conectar a ALMemory (%s:%d): %s" % (
            NAO_IP, NAO_PORT, e)
        sys.exit(1)

    claves = [
        (KEY_SMALL, PAD_SMALL, "pequeno"),
        (KEY_MEDIUM, PAD_MEDIUM, "mediano"),
        (KEY_LARGE, PAD_LARGE, "grande"),
    ]

    counters = {KEY_SMALL: 0, KEY_MEDIUM: 0, KEY_LARGE: 0}
    print "Publicando payloads en ALMemory (cada %.1f s por clave). Ctrl+C para salir.\n" % (
        INTERVAL)
    sys.stdout.flush()

    try:
        while running[0]:
            for clave, pad, etiqueta in claves:
                counters[clave] += 1
                valor = make_payload(pad, counters[clave])
                memory.insertData(clave, valor)
                print "[PUBLISHED] %s (tamano=%s, len=%r, muestra %d)" % (
                    clave, etiqueta, len(valor), counters[clave])
                sys.stdout.flush()
                time.sleep(INTERVAL)
    except KeyboardInterrupt:
        pass
    finally:
        print "\nPublicador de payload detenido."
        sys.stdout.flush()


def run_subscriber():
    """Suscribe a las tres claves y mide intervalo de llegada y jitter por tamano."""
    try:
        memory = ALProxy("ALMemory", NAO_IP, NAO_PORT)
        print "Conectado a ALMemory en %s:%d" % (NAO_IP, NAO_PORT)
    except Exception as e:
        print "ERROR: no se pudo conectar a ALMemory (%s:%d): %s" % (
            NAO_IP, NAO_PORT, e)
        sys.exit(1)

    # Estado por clave: intervalos, ultima llegada, ultimo valor, contador
    estado = {}
    for clave, pad, etiqueta in [
        (KEY_SMALL, PAD_SMALL, "pequeno"),
        (KEY_MEDIUM, PAD_MEDIUM, "mediano"),
        (KEY_LARGE, PAD_LARGE, "grande"),
    ]:
        estado[clave] = {
            "etiqueta": etiqueta,
            "pad": pad,
            "intervals": [],
            "last_arrival": None,
            "last_value": None,
            "count": 0,
        }

    try:
        for clave, pad, etiqueta in [
            (KEY_SMALL, PAD_SMALL, "pequeno"),
            (KEY_MEDIUM, PAD_MEDIUM, "mediano"),
            (KEY_LARGE, PAD_LARGE, "grande"),
        ]:
            memory.subscribeToEvent(clave, "pubsub_payload", "on_payload_change")
        print "Suscrito a claves de payload: %s, %s, %s" % (
            KEY_SMALL, KEY_MEDIUM, KEY_LARGE)
    except Exception as e:
        print "WARN: subscribeToEvent fallo (%s), usando polling." % e

    print "Esperando publicaciones en claves de payload. Ctrl+C para salir.\n"
    sys.stdout.flush()

    try:
        while running[0]:
            for clave, datos in estado.items():
                try:
                    value = memory.getData(clave)
                except Exception:
                    value = None
                if value is not None and value != datos["last_value"]:
                    datos["last_value"] = value
                    arrival_us = now_us()
                    datos["count"] += 1
                    n = datos["count"]

                    tamano_real = len(str(value))
                    if datos["last_arrival"] is not None:
                        interval_us = arrival_us - datos["last_arrival"]
                        datos["intervals"].append(interval_us)
                        print "[SUSCRIBED] %s (tamano=%s, len=%r, muestra %d, llegada=%d us)" % (
                            clave, datos["etiqueta"], tamano_real, n, interval_us)
                    else:
                        print "[SUSCRIBED] %s (tamano=%s, len=%r, primera muestra %d)" % (
                            clave, datos["etiqueta"], tamano_real, n)
                    sys.stdout.flush()
                    datos["last_arrival"] = arrival_us

                    # Estadisticas cada SAMPLES muestras de esta clave
                    if n % SAMPLES == 0 and len(datos["intervals"]) >= 2:
                        m = mean(datos["intervals"][-SAMPLES:])
                        j = std_dev(datos["intervals"][-SAMPLES:])
                        print "[STATS] %s (tamano=%s): intervalo_medio=%.1f us, jitter=%.1f us (ultimas %d)" % (
                            clave, datos["etiqueta"], m, j, SAMPLES)
                        sys.stdout.flush()
            time.sleep(0.02)
    except KeyboardInterrupt:
        pass
    finally:
        try:
            for clave in estado:
                memory.unsubscribeToEvent(clave, "pubsub_payload")
        except Exception:
            pass
        print "\n[RESUMEN] Latencia y jitter por tamano de payload:"
        for clave, datos in estado.items():
            intervals = datos["intervals"]
            if intervals:
                print "  %s (tamano=%s): %d muestras, intervalo_medio=%.1f us, jitter=%.1f us" % (
                    clave, datos["etiqueta"], len(intervals),
                    mean(intervals), std_dev(intervals))
            else:
                print "  %s (tamano=%s): sin intervalos medidos" % (
                    clave, datos["etiqueta"])
        print "Suscriptor de payload detenido."
        sys.stdout.flush()


def main():
    if len(sys.argv) < 2 or sys.argv[1] not in ("pub", "sub"):
        print "Uso: python2.7 pubsub_payload.py [pub|sub]"
        print "  pub : publica payloads de diferente tamano en ALMemory"
        print "  sub : mide intervalo de llegada y jitter por tamano de payload"
        sys.exit(1)

    if sys.argv[1] == "pub":
        run_publisher()
    else:
        run_subscriber()


if __name__ == "__main__":
    main()

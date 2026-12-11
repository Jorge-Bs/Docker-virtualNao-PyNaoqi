#!/usr/bin/env python2.7
# -*- coding: utf-8 -*-
"""
Ejemplo 2 de Publish/Subscribe: medición de latencia y jitter sobre ALMemory.

El publicador escribe un contador incremental en la clave
`example/latency/seq` cada INTERVAL segundos. El suscriptor lee ese valor,
registra el tiempo de llegada de cada muestra y calcula:
  - latencia relativa (tiempo entre muestras consecutivas)
  - jitter (desviación estándar de los intervalos de llegada)

NOTA: ALMemory en NAOqi 2.1 puede truncar enteros a 32 bits, por lo que no
se recomienda almacenar timestamps absolutos de 64 bits. Este ejemplo usa un
contador incremental y mide el jitter a partir del intervalo entre llegadas,
que es robusto frente a esa limitacion.

Ejecutar suscriptor:
    docker run -d --name pubsub_latency_sub --network host \
        -v $(pwd)/naoqi_pySketch/work:/app \
        -e PYTHONPATH=/app:/naoqi/pynaoqi-python2.7-2.1.4.13-linux64 \
        pynaoqi:test python2.7 /app/pubsub_latency.py sub

Ejecutar publicador:
    docker run --rm --network host \
        -v $(pwd)/naoqi_pySketch/work:/app \
        -e PYTHONPATH=/app:/naoqi/pynaoqi-python2.7-2.1.4.13-linux64 \
        pynaoqi:test python2.7 /app/pubsub_latency.py pub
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
SEQ_KEY = "example/latency/seq"
INTERVAL = 0.5  # segundos entre muestras
SAMPLES = 20    # numero de muestras para calcular jitter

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


def run_publisher():
    """Publica un contador incremental en ALMemory."""
    try:
        memory = ALProxy("ALMemory", NAO_IP, NAO_PORT)
        print "Conectado a ALMemory en %s:%d" % (NAO_IP, NAO_PORT)
    except Exception as e:
        print "ERROR: no se pudo conectar a ALMemory (%s:%d): %s" % (
            NAO_IP, NAO_PORT, e)
        sys.exit(1)

    seq = 0
    print "Publicando contador en '%s' cada %.1f s. Ctrl+C para salir.\n" % (
        SEQ_KEY, INTERVAL)
    sys.stdout.flush()

    try:
        while running[0]:
            seq += 1
            memory.insertData(SEQ_KEY, seq)
            print "[PUBLISHED] %s = %d (muestra %d)" % (
                SEQ_KEY, seq, seq)
            sys.stdout.flush()
            time.sleep(INTERVAL)
    except KeyboardInterrupt:
        pass
    finally:
        print "\nPublicador de latencia detenido."
        sys.stdout.flush()


def run_subscriber():
    """Suscribe y mide intervalos de llegada (jitter)."""
    try:
        memory = ALProxy("ALMemory", NAO_IP, NAO_PORT)
        print "Conectado a ALMemory en %s:%d" % (NAO_IP, NAO_PORT)
    except Exception as e:
        print "ERROR: no se pudo conectar a ALMemory (%s:%d): %s" % (
            NAO_IP, NAO_PORT, e)
        sys.exit(1)

    intervals = []  # intervalos de llegada entre muestras (us)
    last_arrival = [None]
    last_seq = [None]
    count = 0

    try:
        memory.subscribeToEvent(
            SEQ_KEY, "pubsub_latency", "on_seq_change")
        print "Suscrito a eventos de '%s'.\n" % (SEQ_KEY,)
    except Exception as e:
        print "WARN: subscribeToEvent fallo (%s), usando polling." % e

    print "Esperando publicaciones en '%s'. Ctrl+C para salir.\n" % (
        SEQ_KEY)
    sys.stdout.flush()

    try:
        while running[0]:
            try:
                value = memory.getData(SEQ_KEY)
            except Exception:
                value = None
            if value is not None and value != last_seq[0]:
                last_seq[0] = value
                arrival_us = now_us()
                count += 1
                if last_arrival[0] is not None:
                    interval_us = arrival_us - last_arrival[0]
                    intervals.append(interval_us)
                    print "[SUSCRIBED] %s = %d  llegada = %d us  (muestra %d)" % (
                        SEQ_KEY, value, interval_us, count)
                else:
                    print "[SUSCRIBED] %s = %d  (primera muestra, %d)" % (
                        SEQ_KEY, value, count)
                sys.stdout.flush()
                last_arrival[0] = arrival_us

                if count % SAMPLES == 0 and len(intervals) >= 2:
                    m = mean(intervals[-SAMPLES:])
                    j = std_dev(intervals[-SAMPLES:])
                    print "[STATS] ultimas %d llegadas: intervalo_medio = %.1f us, jitter = %.1f us" % (
                        SAMPLES, m, j)
                    sys.stdout.flush()
            time.sleep(0.02)
    except KeyboardInterrupt:
        pass
    finally:
        try:
            memory.unsubscribeToEvent(SEQ_KEY, "pubsub_latency")
        except Exception:
            pass
        if intervals:
            print "\n[RESUMEN] %d intervalos medidos." % len(intervals)
            print "[RESUMEN] intervalo_medio = %.1f us" % mean(intervals)
            print "[RESUMEN] intervalo_min = %d us" % min(intervals)
            print "[RESUMEN] intervalo_max = %d us" % max(intervals)
            print "[RESUMEN] jitter (desv. est.) = %.1f us" % std_dev(intervals)
        print "Suscriptor de latencia detenido."
        sys.stdout.flush()


def main():
    if len(sys.argv) < 2 or sys.argv[1] not in ("pub", "sub"):
        print "Uso: python2.7 pubsub_latency.py [pub|sub]"
        print "  pub : publica contador incremental en ALMemory"
        print "  sub : mide intervalos de llegada y jitter"
        sys.exit(1)

    if sys.argv[1] == "pub":
        run_publisher()
    else:
        run_subscriber()


if __name__ == "__main__":
    main()

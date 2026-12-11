#!/usr/bin/env python2.7
# -*- coding: utf-8 -*-
"""
Publicador NAOqi: escribe un contador creciente en ALMemory cada 2 s.

Clave publicada:  example/test/counter
Destino:          localhost:9559 (virtual Nao)

Ejecutar dentro del contenedor pynaoqi:test:
    docker run --rm --network host -v $(pwd)/naoqi_pySketch/work:/app \
        pynaoqi:test python2.7 /app/pubsub_publisher.py
"""
import sys
import time
import signal

try:
    from naoqi import ALProxy
except ImportError as e:
    print "ERROR: no se pudo importar naoqi: %s" % e
    print "Ejecuta este script dentro del contenedor pynaoqi:test."
    sys.exit(1)

NAO_IP = "127.0.0.1"
NAO_PORT = 9559
MEMORY_KEY = "example/test/counter"
INTERVAL = 2.0

running = [True]


def stop(signum, frame):
    running[0] = False


signal.signal(signal.SIGINT, stop)
signal.signal(signal.SIGTERM, stop)


def main():
    try:
        memory = ALProxy("ALMemory", NAO_IP, NAO_PORT)
        print "Conectado a ALMemory en %s:%d" % (NAO_IP, NAO_PORT)
    except Exception as e:
        print "ERROR: no se pudo conectar a ALMemory (%s:%d): %s" % (
            NAO_IP, NAO_PORT, e)
        print "¿Está el contenedor nao:test corriendo con -p 9559:9559?"
        sys.exit(1)

    counter = 0
    print "Publicando en '%s' cada %.1f s. Ctrl+C para salir.\n" % (
        MEMORY_KEY, INTERVAL)
    sys.stdout.flush()

    try:
        while running[0]:
            counter += 1
            memory.insertData(MEMORY_KEY, counter)
            print "[PUBLISHED] %s = %d" % (MEMORY_KEY, counter)
            sys.stdout.flush()
            time.sleep(INTERVAL)
    except KeyboardInterrupt:
        pass
    finally:
        print "\nPublicador detenido."
        sys.stdout.flush()


if __name__ == "__main__":
    main()

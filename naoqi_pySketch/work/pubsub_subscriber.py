#!/usr/bin/env python2.7
# -*- coding: utf-8 -*-
"""
Suscriptor NAOqi: se suscribe a cambios de example/test/counter en ALMemory.

Cuando el publicador escribe un nuevo valor, NAOqi invoca el callback
definido en nao_memory_callback.on_memory_changed.

Ejecutar dentro del contenedor pynaoqi:test (el módulo de callback debe
estar en PYTHONPATH, por eso se monta /app y se establece PYTHONPATH):
    docker run --rm --network host \
        -v $(pwd)/naoqi_pySketch/work:/app \
        -e PYTHONPATH=/app:/naoqi/pynaoqi-python2.7-2.1.4.13-linux64 \
        pynaoqi:test python2.7 /app/pubsub_subscriber.py
"""
import sys
import signal

try:
    from naoqi import ALProxy
except ImportError as e:
    print "ERROR: no se pudo importar naoqi: %s" % e
    print "Ejecuta este script dentro del contenedor pynaoqi:test."
    sys.exit(1)

# El módulo de callback debe ser importable por NAOqi (C++).
import nao_memory_callback  # noqa: F401  (registra el callback)

NAO_IP = "127.0.0.1"
NAO_PORT = 9559
MEMORY_KEY = "example/test/counter"
CALLBACK_MODULE = "nao_memory_callback"
CALLBACK_METHOD = "on_memory_changed"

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

    try:
        memory.subscribeToEvent(
            MEMORY_KEY, CALLBACK_MODULE, CALLBACK_METHOD)
        print "Suscrito a eventos de '%s' (callback %s.%s)" % (
            MEMORY_KEY, CALLBACK_MODULE, CALLBACK_METHOD)
    except Exception as e:
        print "ERROR al suscribirse: %s" % e
        sys.exit(1)

    print "Esperando publicaciones en '%s'. Ctrl+C para salir.\n" % (
        MEMORY_KEY)
    sys.stdout.flush()

    try:
        while running[0]:
            # Bucle de espera; NAOqi llama al callback desde su propio hilo
            import time
            time.sleep(0.5)
    except KeyboardInterrupt:
        pass
    finally:
        try:
            memory.unsubscribeToEvent(MEMORY_KEY, CALLBACK_MODULE)
            print "\nSuscripción cancelada."
        except Exception:
            pass
        print "Suscriptor detenido."
        sys.stdout.flush()


if __name__ == "__main__":
    main()

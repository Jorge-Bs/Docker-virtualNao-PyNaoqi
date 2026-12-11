#!/usr/bin/env python2.7
# -*- coding: utf-8 -*-
"""
Ejemplo NAOqi: subscribeToEvent (suscripcion a eventos de ALMemory).

Este ejemplo muestra como funciona la suscripcion a eventos en NAOqi:
  1. Se conecta a ALMemory (localhost:9559).
  2. Se suscribe a un evento con memory.subscribeToEvent(clave, modulo, metodo).
  3. NAOqi invoca el callback cada vez que cambie la clave suscrita.
  4. Se publica un valor en la misma clave para disparar el evento.
  5. Al terminar (Ctrl+C) se cancela la suscripcion con unsubscribeToEvent.

Concepto clave para el alumno:
  - subscribeToEvent registra un callback que NAOqi llama desde su propio hilo
    cuando el evento/clave suscrita se modifica.
  - El callback recibe tres argumentos: (clave, valor, mensaje).
  - El modulo de callback debe ser importable por NAOqi (C++), por lo que
    debe estar en PYTHONPATH (se monta /app y se establece PYTHONPATH).
  - Hay que mantener el hilo principal vivo (time.sleep) para que NAOqi
    pueda seguir invocando al callback.
  - Siempre conviene hacer unsubscribeToEvent al salir para no dejar
    suscripciones activas en el Nao.

Clave usada:   example/subscribe_event/demo
Destino:       localhost:9559 (virtual Nao)

Ejecutar dentro del contenedor pynaoqi:test:
    docker run --rm --network host \
        -v $(pwd)/naoqi_pySketch/work:/app \
        -e PYTHONPATH=/app:/naoqi/pynaoqi-python2.7-2.1.4.13-linux64 \
        pynaoqi:test python2.7 /app/subscribe_event.py
"""
import sys
import time
import signal
import threading

try:
    from naoqi import ALProxy
except ImportError as e:
    print "ERROR: no se pudo importar naoqi: %s" % e
    print "Ejecuta este script dentro del contenedor pynaoqi:test."
    sys.exit(1)

# El modulo de callback debe ser importable por NAOqi (C++).
import nao_subscribe_event_callback  # noqa: F401  (registra el callback)

NAO_IP = "127.0.0.1"
NAO_PORT = 9559
MEMORY_KEY = "example/subscribe_event/demo"
PUBLISH_INTERVAL = 2.0  # segundos entre publicaciones para disparar el evento

CALLBACK_MODULE = "nao_subscribe_event_callback"
CALLBACK_METHOD = "on_event_changed"

running = [True]


def stop(signum, frame):
    running[0] = False


signal.signal(signal.SIGINT, stop)
signal.signal(signal.SIGTERM, stop)


def run_publisher(memory):
    """Publica un valor creciente en la clave cada PUBLISH_INTERVAL segundos.

    Cada insercion en ALMemory dispara el evento suscrito, por lo que el
    callback on_event_changed se invoca automaticamente.
    """
    counter = 0
    while running[0]:
        try:
            counter += 1
            memory.insertData(MEMORY_KEY, counter)
            print "[PUBLISHED] %s = %d" % (MEMORY_KEY, counter)
            sys.stdout.flush()
        except Exception as e:
            print "ERROR al publicar: %s" % e
            break
        time.sleep(PUBLISH_INTERVAL)


def main():
    try:
        memory = ALProxy("ALMemory", NAO_IP, NAO_PORT)
        print "Conectado a ALMemory en %s:%d" % (NAO_IP, NAO_PORT)
    except Exception as e:
        print "ERROR: no se pudo conectar a ALMemory (%s:%d): %s" % (
            NAO_IP, NAO_PORT, e)
        print "¿Esta el contenedor nao:test corriendo con -p 9559:9559?"
        sys.exit(1)

    # Suscripcion al evento: NAOqi llamara al callback cada vez que cambie
    # MEMORY_KEY. El modulo se pasa como cadena para que NAOqi (C++) pueda
    # importarlo y localizar el metodo de callback.
    try:
        memory.subscribeToEvent(
            MEMORY_KEY, CALLBACK_MODULE, CALLBACK_METHOD)
        print "Suscrito a eventos de '%s' (callback %s.%s)" % (
            MEMORY_KEY, CALLBACK_MODULE, CALLBACK_METHOD)
    except Exception as e:
        print "ERROR al suscribirse: %s" % e
        sys.exit(1)

    print "Publicando en '%s' cada %.1f s para disparar el evento." % (
        MEMORY_KEY, PUBLISH_INTERVAL)
    print "Ctrl+C para salir.\n"
    sys.stdout.flush()

    # Hilo que publica valores para provocar los eventos.
    publisher = threading.Thread(target=run_publisher, args=(memory,))
    publisher.daemon = True
    publisher.start()

    try:
        # Bucle principal: se mantiene vivo para que NAOqi invoque al callback.
        while running[0]:
            time.sleep(0.5)
    except KeyboardInterrupt:
        pass
    finally:
        running[0] = False
        try:
            memory.unsubscribeToEvent(MEMORY_KEY, CALLBACK_MODULE)
            print "\nSuscripcion cancelada."
        except Exception:
            pass
        print "Ejemplo subscribeEvent detenido."
        sys.stdout.flush()


if __name__ == "__main__":
    main()

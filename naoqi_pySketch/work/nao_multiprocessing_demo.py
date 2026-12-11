#!/usr/bin/env python2.7
# -*- coding: utf-8 -*-
"""
Ejemplo NAOqi: Multihilo / Multiproceso con ALMemory y ALBroker.

Demuestra como NAOqi invoca callbacks desde sus propios hilos (el framework
qi / ALBroker gestiona un pool de hilos interno) y como el código Python
debe proteger el estado compartido con locks, ya que:
  - Los callbacks de ALMemory llegan en hilos de NAOqi, no en el hilo main.
  - Python 2.7 tiene GIL, pero las operaciones no atomicas siguen necesitando
    sincronizacion explícita entre hilos.

Flujo:
  1. Se conecta a ALMemory y se suscribe a example/multithread/contador.
  2. Un hilo publicador escribe valores cada 1 s (dispara eventos).
  3. Los callbacks de NAOqi (en hilos NAOqi) encolan los valores recibidos.
  4. Un hilo worker consume la cola e imprime, usando un Lock para el
     contador compartido.

Clave usada:   example/multithread/contador
Destino:       localhost:9559 (virtual Nao)

Ejecutar dentro del contenedor pynaoqi:test:
    docker run --rm --network host \
        -v $(pwd)/naoqi_pySketch/work:/app \
        -e PYTHONPATH=/app:/naoqi/pynaoqi-python2.7-2.1.4.13-linux64 \
        pynaoqi:test python2.7 /app/nao_multiprocessing_demo.py
"""
import sys
import time
import signal
import threading
import Queue

try:
    from naoqi import ALProxy
except ImportError as e:
    print "ERROR: no se pudo importar naoqi: %s" % e
    print "Ejecuta este script dentro del contenedor pynaoqi:test."
    sys.exit(1)

NAO_IP = "127.0.0.1"
NAO_PORT = 9559
MEMORY_KEY = "example/multithread/contador"
PUBLISH_INTERVAL = 1.0

running = [True]


def stop(signum, frame):
    running[0] = False


signal.signal(signal.SIGINT, stop)
signal.signal(signal.SIGTERM, stop)

# Cola entre el callback de NAOqi (hilos NAOqi) y el worker (hilo Python).
event_queue = Queue.Queue()
# Lock para proteger el contador compartido entre hilos.
shared_lock = threading.Lock()
shared_counter = [0]
processed = [0]


def on_event_changed(key, value, message):
    """Callback invocado por NAOqi en uno de sus hilos internos."""
    # Encolamos para procesar en el worker (evita hacer trabajo pesado
    # directamente dentro del callback de NAOqi).
    event_queue.put((key, value, message))
    sys.stdout.flush()


class Worker(threading.Thread):
    """Hilo worker que procesa eventos de NAOqi de forma secuencial."""

    def __init__(self):
        threading.Thread.__init__(self)
        self.daemon = True

    def run(self):
        while running[0]:
            try:
                key, value, message = event_queue.get(timeout=0.5)
            except Queue.Empty:
                continue
            # Seccion critica protegida por lock.
            with shared_lock:
                shared_counter[0] += 1
                processed[0] += 1
                current = shared_counter[0]
                total = processed[0]
            print "[WORKER] clave=%r valor=%r  (procesados=%d, compartido=%d)" % (
                key, value, total, current)
            sys.stdout.flush()


def run_publisher(memory):
    """Hilo publicador que dispara eventos en ALMemory."""
    counter = 0
    while running[0]:
        try:
            counter += 1
            memory.insertData(MEMORY_KEY, counter)
            print "[PUBLISHER] %s = %d" % (MEMORY_KEY, counter)
            sys.stdout.flush()
        except Exception as e:
            print "ERROR publicando: %s" % e
            break
        time.sleep(PUBLISH_INTERVAL)


def main():
    try:
        memory = ALProxy("ALMemory", NAO_IP, NAO_PORT)
        print "Conectado a ALMemory en %s:%d" % (NAO_IP, NAO_PORT)
    except Exception as e:
        print "ERROR: no se pudo conectar a ALMemory (%s:%d): %s" % (
            NAO_IP, NAO_PORT, e)
        sys.exit(1)

    try:
        memory.subscribeToEvent(MEMORY_KEY, "__main__", "on_event_changed")
        print "Suscrito a eventos de '%s'." % MEMORY_KEY
    except Exception as e:
        print "ERROR al suscribirse: %s" % e
        sys.exit(1)

    # Hilo worker (procesa eventos de NAOqi).
    worker = Worker()
    worker.start()

    # Hilo publicador (dispara eventos cada 1 s).
    publisher = threading.Thread(target=run_publisher, args=(memory,))
    publisher.daemon = True
    publisher.start()

    print "Multihilo NAOqi activo. Ctrl+C para salir.\n"
    sys.stdout.flush()

    try:
        while running[0]:
            time.sleep(0.5)
    except KeyboardInterrupt:
        pass
    finally:
        running[0] = False
        try:
            memory.unsubscribeToEvent(MEMORY_KEY, "__main__")
            print "\nSuscripcion cancelada."
        except Exception:
            pass
        print "Total eventos procesados: %d" % processed[0]
        print "Ejemplo multihilo detenido."
        sys.stdout.flush()


if __name__ == "__main__":
    main()

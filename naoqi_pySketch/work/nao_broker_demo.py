#!/usr/bin/env python2.7
# -*- coding: utf-8 -*-
"""
Ejemplo NAOqi: registro de un modulo Python como servicio remoto.

En NAOqi 2.1 el servicio directorio de qi es el mecanismo vigente para
exponer modulos Python como servicios remotos (ALBroker/ALModule siguen
existiendo por compatibilidad, pero el registro y las llamadas remotas se
realizan sobre qi). El ejemplo muestra:

  - Modo broker: crea una ``qi.Session`` que escucha en el puerto 55555
    (``listenStandalone``) y registra ``ModuloSaludo`` (``registerService``).
    Ademas se conecta al NAO virtual (127.0.0.1:9559) y se suscribe al
    evento "example/broker/saludo" para invocar el callback del modulo.
  - Modo client: se conecta al servicio directorio del broker en el puerto
    55555, obtiene el servicio ``ModuloSaludo`` y llama a sus metodos.
    Finalmente publica un valor en ALMemory para disparar el evento.

Concepto clave para el alumno:
  - Un servicio directorio de qi permite que un proceso Python exponga un
    objeto como servicio remoto.
  - Los metodos publicos del objeto quedan invocables desde otro proceso.
  - El broker escucha en un puerto propio (55555) y se conecta al Nao (9559).

Ejecutar broker:
    docker run -d --name nao_broker --network host \
        -v $(pwd)/naoqi_pySketch/work:/app \
        -e PYTHONPATH=/app:/naoqi/pynaoqi-python2.7-2.1.4.13-linux64 \
        pynaoqi:test python2.7 /app/nao_broker_demo.py broker

Ejecutar client:
    docker run --rm --network host \
        -v $(pwd)/naoqi_pySketch/work:/app \
        -e PYTHONPATH=/app:/naoqi/pynaoqi-python2.7-2.1.4.13-linux64 \
        pynaoqi:test python2.7 /app/nao_broker_demo.py client
"""
import sys
import time
import signal

try:
    import qi
    from naoqi import ALProxy
except ImportError as e:
    print "ERROR: no se pudo importar naoqi/qi: %s" % e
    print "Ejecuta este script dentro del contenedor pynaoqi:test."
    sys.exit(1)

import nao_broker_module

NAO_IP = "127.0.0.1"
NAO_PORT = 9559
BROKER_PORT = 55555
MODULE_NAME = "ModuloSaludo"
MEMORY_KEY = "example/broker/saludo"

running = [True]


def stop(signum, frame):
    running[0] = False


signal.signal(signal.SIGINT, stop)
signal.signal(signal.SIGTERM, stop)


def run_broker():
    """Expone ModuloSaludo como servicio remoto y espera llamadas."""
    try:
        app = qi.Application(["nao_broker_demo"])
        app.start()
    except Exception as e:
        print "ERROR al conectar con NAOqi (%s:%d): %s" % (
            NAO_IP, NAO_PORT, e)
        sys.exit(1)

    modulo = nao_broker_module.ModuloSaludo()

    # Suscripcion al evento de ALMemory mediante el signal de qi.
    try:
        memory = app.session.service("ALMemory")
        subscriber = memory.subscriber(MEMORY_KEY)
        subscriber.signal.connect(modulo.onSaludoDisparado)
    except Exception as e:
        print "ERROR al suscribirse a '%s': %s" % (MEMORY_KEY, e)
        sys.exit(1)

    # Servicio directorio propio del broker en el puerto 55555.
    try:
        broker_session = qi.Session()
        broker_session.listenStandalone("tcp://0.0.0.0:%d" % BROKER_PORT)
        broker_session.registerService(MODULE_NAME, modulo)
    except Exception as e:
        print "ERROR al crear el servicio directorio: %s" % e
        sys.exit(1)

    print "Broker escuchando en 0.0.0.0:%d, conectado a NAO %s:%d" % (
        BROKER_PORT, NAO_IP, NAO_PORT)
    print "Modulo '%s' registrado en el broker." % MODULE_NAME
    print "Broker listo. Esperando llamadas de clientes. Ctrl+C para salir.\n"
    sys.stdout.flush()

    try:
        while running[0]:
            time.sleep(0.5)
    except KeyboardInterrupt:
        pass
    finally:
        print "\nBroker detenido."
        sys.stdout.flush()


def run_client():
    """Se conecta al servicio remoto y llama a sus metodos."""
    try:
        broker_session = qi.Session()
        broker_session.connect("tcp://127.0.0.1:%d" % BROKER_PORT)
        modulo = broker_session.service(MODULE_NAME)
        print "Conectado al modulo remoto '%s' en el puerto %d" % (
            MODULE_NAME, BROKER_PORT)
    except Exception as e:
        print "ERROR: no se pudo conectar al modulo '%s' (puerto %d): %s" % (
            MODULE_NAME, BROKER_PORT, e)
        print "¿Esta el contenedor con el broker corriendo (--network host)?"
        sys.exit(1)

    # Llamar a saludar()
    try:
        respuesta = modulo.saludar("alumno")
        print "[CLIENTE] saludar('alumno') -> %r" % respuesta
        sys.stdout.flush()
    except Exception as e:
        print "ERROR llamando a saludar: %s" % e

    # Llamar a sumar()
    try:
        resultado = int(modulo.sumar(21, 21))
        print "[CLIENTE] sumar(21, 21) -> %r" % resultado
        sys.stdout.flush()
    except Exception as e:
        print "ERROR llamando a sumar: %s" % e

    # Disparar el evento publicando en ALMemory.
    try:
        memory = ALProxy("ALMemory", NAO_IP, NAO_PORT)
        memory.raiseEvent(MEMORY_KEY, "evento desde ALBroker")
        print "[CLIENTE] Publicado en '%s' para disparar el evento." % (
            MEMORY_KEY)
        sys.stdout.flush()
    except Exception as e:
        print "ERROR publicando en ALMemory: %s" % e

    print "\nCliente terminado."
    sys.stdout.flush()


def main():
    if len(sys.argv) < 2 or sys.argv[1] not in ("broker", "client"):
        print "Uso: python2.7 nao_broker_demo.py [broker|client]"
        print "  broker : expone ModuloSaludo como servicio remoto"
        print "  client : se conecta a ModuloSaludo y llama a sus metodos"
        sys.exit(1)

    if sys.argv[1] == "broker":
        run_broker()
    else:
        run_client()


if __name__ == "__main__":
    main()

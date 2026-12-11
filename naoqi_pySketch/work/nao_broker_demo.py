#!/usr/bin/env python2.7
# -*- coding: utf-8 -*-
"""
Ejemplo NAOqi: ALBroker (registro de modulos Python como servicios remotos).

ALBroker permite crear un broker (conexion con el servicio directorio de
NAOqi) y registrar modulos Python (herederos de ALModule) de modo que queden
expuestos como servicios remotos. Otros proxies pueden:
  - llamar a sus metodos directamente (ALProxy("ModuloSaludo", ip, puertoBroker))
  - suscribirse a eventos que el modulo dispara en ALMemory

Flujo del ejemplo:
  1. Modo broker: crea ALBroker("MiBroker", "0.0.0.0", 55555, "127.0.0.1", 9559)
     y registra ModuloSaludo. Se queda a la espera de llamadas.
  2. Modo client: se conecta a ALProxy("ModuloSaludo", "127.0.0.1", 55555),
     llama saludar() y sumar(), y publica en ALMemory para disparar el evento.

Concepto clave para el alumno:
  - ALBroker es el mecanismo de NAOqi para que un modulo Python forme parte
    del servicio directorio y sea invocable por otros servicios del Nao.
  - El modulo debe heredar de ALModule y sus metodos publicos son remotos.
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
    from naoqi import ALBroker, ALModule, ALProxy
except ImportError as e:
    print "ERROR: no se pudo importar naoqi: %s" % e
    print "Ejecuta este script dentro del contenedor pynaoqi:test."
    sys.exit(1)

# El modulo ALModule debe ser importable para registrarlo en el broker.
import nao_broker_module  # noqa: F401

NAO_IP = "127.0.0.1"
NAO_PORT = 9559
BROKER_NAME = "MiBroker"
BROKER_IP = "0.0.0.0"
BROKER_PORT = 55555
MODULE_NAME = "ModuloSaludo"
MEMORY_KEY = "example/broker/saludo"

running = [True]


def stop(signum, frame):
    running[0] = False


signal.signal(signal.SIGINT, stop)
signal.signal(signal.SIGTERM, stop)


def run_broker():
    """Levanta el broker y registra el modulo ModuloSaludo."""
    try:
        broker = ALBroker(BROKER_NAME, BROKER_IP, BROKER_PORT,
                          NAO_IP, NAO_PORT)
        print "Broker '%s' escuchando en %s:%d, conectado a NAO %s:%d" % (
            BROKER_NAME, BROKER_IP, BROKER_PORT, NAO_IP, NAO_PORT)
    except Exception as e:
        print "ERROR al crear el broker: %s" % e
        sys.exit(1)

    try:
        modulo = nao_broker_module.ModuloSaludo(MODULE_NAME)
        print "Modulo '%s' registrado en el broker." % MODULE_NAME
    except Exception as e:
        print "ERROR al registrar el modulo: %s" % e
        try:
            broker.shutdown()
        except Exception:
            pass
        sys.exit(1)

    print "Broker listo. Esperando llamadas de clientes. Ctrl+C para salir.\n"
    sys.stdout.flush()

    try:
        while running[0]:
            time.sleep(0.5)
    except KeyboardInterrupt:
        pass
    finally:
        running[0] = False
        try:
            broker.shutdown()
            print "\nBroker detenido."
        except Exception:
            pass
        sys.stdout.flush()


def run_client():
    """Se conecta al modulo remoto y llama a sus metodos."""
    try:
        modulo = ALProxy(MODULE_NAME, "127.0.0.1", BROKER_PORT)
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
        resultado = modulo.sumar(21, 21)
        print "[CLIENTE] sumar(21, 21) -> %r" % resultado
        sys.stdout.flush()
    except Exception as e:
        print "ERROR llamando a sumar: %s" % e

    # Disparar el evento publicando en ALMemory
    try:
        memory = ALProxy("ALMemory", NAO_IP, NAO_PORT)
        memory.insertData(MEMORY_KEY, "evento desde ALBroker")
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
        print "  broker : levanta ALBroker y registra ModuloSaludo"
        print "  client : se conecta a ModuloSaludo y llama a sus metodos"
        sys.exit(1)

    if sys.argv[1] == "broker":
        run_broker()
    else:
        run_client()


if __name__ == "__main__":
    main()

#!/usr/bin/env python2.7
# -*- coding: utf-8 -*-
"""
Modulo Python expuesto como servicio remoto por el ejemplo ALBroker.

En NAOqi 2.1 el mecanismo vigente para registrar modulos Python como
servicios remotos es el servicio directorio de qi (sucesor de ALBroker):

  - El broker crea un ``qi.Session``, escucha en un puerto propio
    (``listenStandalone``) y registra el objeto Python con
    ``registerService``.
  - Los metodos publicos de la clase quedan expuestos como metodos remotos.
  - Otros procesos pueden conectarse con ``qi.Session().connect(...)`` y
    obtener el servicio con ``session.service("ModuloSaludo")``.

Clase: ModuloSaludo
Metodos expuestos:
  - saludar(nombre) -> str
  - sumar(a, b) -> int
Callback de evento:
  - onSaludoDisparado(value) invocado cuando cambia
    "example/broker/saludo" en ALMemory (via signal de qi).
"""
import sys


class ModuloSaludo:
    def __init__(self):
        pass

    def saludar(self, nombre):
        """Metodo remoto: devuelve un saludo."""
        nombre = str(nombre)
        msg = "Hola, %s!" % nombre
        print "[MODULO] saludar(%r) -> %r" % (nombre, msg)
        sys.stdout.flush()
        return msg

    def sumar(self, a, b):
        """Metodo remoto: devuelve la suma de dos enteros."""
        a = int(a)
        b = int(b)
        resultado = a + b
        print "[MODULO] sumar(%r, %r) -> %r" % (a, b, resultado)
        sys.stdout.flush()
        return resultado

    def onSaludoDisparado(self, value):
        """Callback de evento ALMemory (recibe el nuevo valor de la clave)."""
        print "[EVENTO-BROKER] valor=%r" % (value,)
        sys.stdout.flush()

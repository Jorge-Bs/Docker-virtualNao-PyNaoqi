#!/usr/bin/env python2.7
# -*- coding: utf-8 -*-
"""
Modulo ALModule para el ejemplo ALBroker de NAOqi.

Un modulo heredando de ALModule se registra en un ALBroker y queda expuesto
como un servicio remoto al que otros proxies pueden llamar metodos y
suscribirse a eventos.

Clase: ModuloSaludo
Metodos expuestos:
  - saludar(nombre) -> str
  - sumar(a, b) -> int
Evento:
  - onSaludoDisparado(key, value, message) invocado cuando cambia
    "example/broker/saludo" en ALMemory.
"""
import sys

from naoqi import ALModule


class ModuloSaludo(ALModule):
    def __init__(self, name):
        ALModule.__init__(self, name)

    def saludar(self, nombre):
        """Metodo remoto: devuelve un saludo."""
        msg = "Hola, %s!" % nombre
        print "[MODULO] saludar(%r) -> %r" % (nombre, msg)
        sys.stdout.flush()
        return msg

    def sumar(self, a, b):
        """Metodo remoto: devuelve la suma de dos enteros."""
        resultado = a + b
        print "[MODULO] sumar(%r, %r) -> %r" % (a, b, resultado)
        sys.stdout.flush()
        return resultado

    def onSaludoDisparado(self, key, value, message):
        """Callback de evento ALMemory."""
        print "[EVENTO-BROKER] clave=%r valor=%r mensaje=%r" % (
            key, value, message)
        sys.stdout.flush()

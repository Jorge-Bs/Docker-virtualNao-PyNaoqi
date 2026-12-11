#!/usr/bin/env python2.7
# -*- coding: utf-8 -*-
"""
Módulo de callback para ALMemory.

NAOqi (C++) llama a este módulo cuando cambia una clave suscrita.
Debe estar disponible en PYTHONPATH para que pynaoqi lo encuentre.
"""


def on_memory_changed(key, value, message):
    """Callback invocado por NAOqi cuando cambia MEMORY_KEY."""
    print "[SUSCRIBED] %s = %r  (mensaje: %s)" % (key, value, message)
    sys.stdout.flush()


# Permitir importar como módulo y también exponer la función en __main__
import sys

if __name__ == "__main__":
    print "Este módulo no se ejecuta solo. Úsalo con pubsub_subscriber.py"
    sys.exit(0)

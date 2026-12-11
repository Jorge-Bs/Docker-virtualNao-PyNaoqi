#!/usr/bin/env python2.7
# -*- coding: utf-8 -*-
"""
Modulo de callback para el ejemplo subscribeEvent de ALMemory.

NAOqi (C++) llama a este modulo cuando cambia una clave suscrita.
Debe estar disponible en PYTHONPATH para que pynaoqi lo encuentre.
"""

import sys


def on_event_changed(key, value, message):
    """Callback invocado por NAOqi cuando cambia la clave suscrita."""
    print "[EVENTO] clave=%r  valor=%r  mensaje=%r" % (key, value, message)
    sys.stdout.flush()


if __name__ == "__main__":
    print "Este modulo no se ejecuta solo. Usalo con subscribe_event.py"
    sys.exit(0)

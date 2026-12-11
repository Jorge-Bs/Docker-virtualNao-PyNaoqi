# Docker_Nao_Robot (Español)

Gracias a este proyecto es posible operar el robot [NAO-V5](http://doc.aldebaran.com/2-1/family/robots/dimensions_robot.html) de Aldebaran mediante el framework Naoqi, que solo ejecuta comandos en Python 2.7. Este framework (obsoleto desde 2020 junto con su versión de Python) no es ejecutable en dispositivos nuevos, y menos aún en arquitecturas ARM. Gracias a estos dos contenedores Docker y al entorno de desarrollo basado en [SpecialK](https://gitlab.com/Tetsuo-tek/SpecialK.git)/[SkRobot](https://gitlab.com/Tetsuo-tek/SkRobot.git) se ha logrado recrear un Nao virtual que integra el SDK naoqi_amd64 y un entorno de desarrollo con Python 2.7 y pynaoqi. En las carpetas `naoqi_virtual` y `naoqi_pySketch` se proporcionan los Dockerfiles que emulan un sistema Linux con arquitectura amd64. Simplemente construye estos dos Dockerfiles para crear una imagen ejecutable que dé vida a dos contenedores separados. A continuación se explica paso a paso cómo crear ambos contenedores.

## Creación del contenedor naoqi_virtual

Entra en la carpeta naoqi_virtual y ejecuta el siguiente comando para crear la imagen:

```bash
cd naoqi_virtual

docker buildx build --platform linux/amd64 -t nao .
```

Una vez creada la imagen, ejecuta el comando para crear el contenedor exponiendo el puerto 9559 en el que escucha el Nao:

```bash
docker run -it --name virtual_nao -p 9559:9559 nao
```

Al ejecutar este comando, el contenedor se iniciará y se ejecutará automáticamente el Nao virtual.

## Creación del contenedor naoqi_pySketch

Entra en la carpeta naoqi_pySketch y ejecuta el siguiente comando para crear la imagen:

```bash
docker buildx build --platform linux/amd64 -t pynaoqi .
```

Ahora procedemos a crear el contenedor habilitando la carpeta de trabajo como punto de comunicación entre la máquina anfitriona y el contenedor, con el comando que se muestra a continuación:

```bash
docker run -it --name naoqi_pySketch -v /ruta_absoluta/trabajo:/app pynaoqi
```

Si has seguido los pasos correctamente, todo estará listo, solo te deseamos mucha diversión.

## Notas importantes

- **Arquitectura:** el SDK NAOqi (`naoqi-amd64-2.1.4.13-linux64`) y la imagen base `python:2.7` son **solo amd64**, por lo que la imagen debe construirse con `--platform linux/amd64`. Construir para `arm64` no funcionará con estos binarios.
- **Tarballs del SDK (Git LFS):** `naoqi-amd64-2.1.4.13.tar.bz2` (y `pynaoqi-*.tar.gz` en `naoqi_pySketch`) están rastreados por Git LFS (véase `.gitattributes`). Antes de construir, asegúrate de que los archivos binarios reales estén presentes en el árbol de trabajo (por ejemplo, `git lfs pull`). Los punteros comprometidos (~133 bytes) no son archivos válidos y la extracción con `tar` fallará.
- **Base image:** `python:2.7` está basada en Debian buster (EOL); sus repositorios se movieron a `archive.debian.org`, lo cual ya está corregido en el `Dockerfile`.

# Docker_Nao_Robot

Thanks to this project it will be possible to perfectly operate the [NAO-V5](http://doc.aldebaran.com/2-1/family/robots/dimensions_robot.html) robot from [Aldebaran], which, thanks to the Naoqi framework, can only execute commands in python2.7. This framework, deprecated in 2020 along with its python version, is not executable on new devices, even more so on devices using ARM architecture. Thanks to the creation of these two Docker containers and the development environment based on [SpecialK](https://gitlab.com/Tetsuo-tek/SpecialK.git)/[SkRobot](https://gitlab.com/Tetsuo-tek/SkRobot.git) we have managed not only to recreate a virtual Nao that perfectly integrates the SDK_naoqi_amd64 but also a development environment containing Python2.7 and pynaoqi. In the two folders naoqi_pySketch and naoqi_virtual, Docker files have been provided that emulate a Linux system with amd64 architecture. Simply build these two docker files to create a docker image that can be executed, giving life to two separate containers. Now step by step we will guide you in the creation of these two containers.

## Creation of the naoqi_virtual container

Go into the naoqi_virtual folder and execute the following command to create the image:

```bash
cd naoqi_virtual

docker buildx build --platform linux/amd64 -t nao .
```

Once the image is created, we must execute the command to create the container exposing port 9559 on which the Nao is listening, by running this command:

```bash
docker run -it --name virtual_nao -p 9559:9559 nao
```

Once this command is executed, our container will be started and our virtual Nao will be automatically executed.

> **Note on architecture:** the NAOqi SDK (`naoqi-amd64-2.1.4.13-linux64`) and the `python:2.7` base image are **amd64-only**, so the image must be built for `--platform linux/amd64`. Building for `arm64` will not work with these binaries.

> **Note on the SDK tarballs:** `naoqi-amd64-2.1.4.13.tar.bz2` (and `pynaoqi-*.tar.gz` in `naoqi_pySketch`) are tracked by Git LFS (see `.gitattributes`). Before building, make sure the real binary archives are present in the working tree (e.g. `git lfs pull`). The committed pointers (~133 bytes) are not valid archives and `tar` extraction will fail.

## Creation of the naoqi_pySketch container

Go into the naoqi_pySketch folder and execute the following command to create the image:

```bash
docker buildx build --platform linux/amd64 -t pynaoqi .
```

Now we will proceed with the creation of the container enabling the work folder as a communication point between the host machine and the container with the command as shown below:

```bash
docker run -it --name naoqi_pySketch -v /absolute_path/work:/app pynaoqi
```

At this point, if you have followed the steps properly, everything will be ready, so we just wish you a lot of fun.

## Publish / Subscribe example with ALMemory

A complete publish/subscribe example is provided in `naoqi_pySketch/work/`:

- `pubsub_publisher.py` — writes a growing counter to ALMemory key `example/test/counter` every 2 s.
- `pubsub_subscriber.py` — subscribes to changes of that key and prints them via a NAOqi callback.
- `nao_memory_callback.py` — callback module invoked by NAOqi when the key changes.

### 1. Start the virtual Nao (server)

```bash
cd naoqi_virtual
docker run -d --name virtual_nao -p 9559:9559 nao
sleep 5
docker logs virtual_nao | grep ALMemory
```

### 2. Start the subscriber

From the repository root (`Docker-virtualNao-PyNaoqi/`):

```bash
docker run -d --name pubsub_subscriber --network host \
  -v $(pwd)/naoqi_pySketch/work:/app \
  -e PYTHONPATH=/app:/naoqi/pynaoqi-python2.7-2.1.4.13-linux64 \
  pynaoqi:test python2.7 /app/pubsub_subscriber.py
```

Expected output (from `docker logs pubsub_subscriber`):
```
Conectado a ALMemory en 127.0.0.1:9559
Suscrito a eventos de 'example/test/counter' (callback nao_memory_callback.on_memory_changed)
Esperando publicaciones en 'example/test/counter'. Ctrl+C para salir.
```

### 3. Start the publisher

```bash
docker run --rm --network host \
  -v $(pwd)/naoqi_pySketch/work:/app \
  -e PYTHONPATH=/app:/naoqi/pynaoqi-python2.7-2.1.4.13-linux64 \
  pynaoqi:test python2.7 /app/pubsub_publisher.py
```

Expected output:
```
Conectado a ALMemory en 127.0.0.1:9559
Publicando en 'example/test/counter' cada 2.0 s. Ctrl+C para salir.

[PUBLISHED] example/test/counter = 1
[PUBLISHED] example/test/counter = 2
...
```

The subscriber will print each received value via its NAOqi callback:
```
[SUSCRIBED] example/test/counter = 1  (mensaje: ...)
[SUSCRIBED] example/test/counter = 2  (mensaje: ...)
```

### Cleanup

```bash
docker stop virtual_nao pubsub_subscriber 2>/dev/null
docker rm virtual_nao pubsub_subscriber 2>/dev/null
```

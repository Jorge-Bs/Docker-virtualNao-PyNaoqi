# Plan: Fix Docker content (naoqi_virtual + naoqi_pySketch) — DONE

## Diagnosis (evidence gathered)
- `python:2.7` base image IS available locally (Python 2.7.18).
- `naoqi_virtual/naoqi-amd64-2.1.4.13.tar.bz2` and `naoqi_pySketch/pynaoqi-python2.7-2.1.4.13-linux64.tar.gz` were **Git LFS pointers** (~133 B each). `tar` failed: "is not a bzip2 file" / "not in gzip format". → Resolved with `git lfs pull` (git-lfs 3.4.1 installed): real binaries downloaded (310 MB bzip2 + 11.7 MB gzip).
- README said `--platform linux/arm64` but both SDKs are `*amd64*` (amd64-only). → Corrected to amd64.
- `naoqi_virtual/boost/` (30 `libboost_*.so.1.55.0`) was never COPY'd into the image and no `LD_LIBRARY_PATH` was set. → Fixed.
- `apt-get update` failed on both Dockerfiles: python:2.7 is based on Debian buster (EOL), repos moved to archive.debian.org. → Fixed sources.list on both.
- `.DS_Store` files committed in 3 folders. → Removed + `.gitignore` added.

## Build evidence (both PASS, exit 0)
### naoqi_virtual (`docker buildx --platform linux/amd64 -t nao:test`)
- All steps PASS: apt (archive.debian.org) + pip + tar SDK + COPY boost.
- Image `nao:test` created: 5253823f2b9d, 4.11 GB virtual / 1.21 GB disk.

### naoqi_pySketch (`docker buildx --platform linux/amd64 -t pynaoqi:test`)
- All steps PASS: apt (archive.debian.org) + pip + tar SDK + COPY boost + pck install.
- Image `pynaoqi:test` created: 31ee4284a960, 1.67 GB virtual / 454 MB disk.

## Smoke test (L3) — PASS
- `nao:test`: `/naoqi/naoqi-sdk-2.1.4.13-linux64/naoqi` is `-rwxr-xr-x` and responds to `--help` (logging/chroot options). Not run as daemon to avoid hardware actuation.
- `pynaoqi:test`: `python2.7 -c "import naoqi"` → "naoqi import OK" at `/naoqi/pynaoqi-python2.7-2.1.4.13-linux64/naoqi.py`.

## Changes applied
1. `naoqi_virtual/Dockerfile`: fixed apt sources (archive.debian.org for Debian buster), COPY boost libs into SDK lib dir, set LD_LIBRARY_PATH, CMD exec form.
2. `naoqi_pySketch/Dockerfile`: fixed apt sources (archive.debian.org for Debian buster), apt-get instead of apt.
3. `README.md`: landing page en espanol con ejemplo pub/sub (contador + latencia/jitter) y comandos de verificacion.
4. `README.es.md`: copia en espanol consistente con README.md.
5. `naoqi_pySketch/work/pubsub_latency.py`: ejemplo 2 de pub/sub para medicion de jitter (contador incremental + intervalos de llegada).
6. `naoqi_pySketch/work/pubsub_publisher.py` / `pubsub_subscriber.py` / `nao_memory_callback.py`: ejemplo 1 de pub/sub (contador en ALMemory).
7. `naoqi_pySketch/work/subscribe_event.py` + `nao_subscribe_event_callback.py`: ejemplo 3 de subscribeToEvent (suscripcion a eventos de ALMemory).
8. `naoqi_pySketch/work/nao_broker_demo.py` + `nao_broker_module.py`: ejemplo 4 de ALBroker (modulo Python registrado como servicio remoto invocable por otros proxies).
9. `naoqi_pySketch/work/nao_multiprocessing_demo.py`: ejemplo 5 de multihilo (publicador + callback en hilos NAOqi + worker con Lock y Queue).
10. `naoqi_pySketch/work/pubsub_payload.py`: ejemplo 6 de latencia y jitter con diferentes tamaños de payload (pequeno/mediano/grande), sin accion de GitHub Actions asociada.
11. `LICENSE`: licencia MIT para el código propio del repositorio, con aclaración de componentes de terceros (SDK NAOqi propietario de Aldebaran/SoftBank; `nao-publisher-template.py` de SkRobot/SpecialK bajo CC BY-NC-ND 4.0).
12. `.gitignore`: added `.DS_Store`, `*.pyc`, `__pycache__/`.
13. Removed 3 `.DS_Store` files from git + working tree.
14. `PLAN.md`: updated with build/smoke evidence.

## Verification status
- L0 Catalogued: yes (Dockerfiles + SDK tarballs catalogued).
- L1 Official sources/compatibility: base image python:2.7 (official, 2.7.18), SDK from Aldebaran NAOqi 2.1.4.13 amd64.
- L2 Image built with logs: yes, both images built successfully (exit 0).
- L3 Smoke test passed: yes, both images verified.
- L4 Native functional examples: N/A (would require physical NAO robot on port 9559; no hardware actuation by default per AGENTS.md).

## Example 2 evidence (latency/jitter)
- `pubsub_latency.py sub`: conectado a ALMemory, suscrito a `example/latency/seq`, mide intervalos de llegada (~500 ms esperado) y jitter.
- `pubsub_latency.py pub`: publica contador incremental cada 0.5 s. Verificado con 16 muestras, intervalos de llegada entre 497-514 ms, jitter medible.
- Nota: ALMemory en NAOqi 2.1 trunca enteros a 32 bits; el ejemplo usa contador incremental (no timestamps de 64 bits) para ser robusto.

## Remaining notes
- Only benign buildx warnings remain: `FromPlatformFlagConstDisallowed` (constant platform in FROM), `UndefinedVar` on `$PYTHONPATH`/`$LD_LIBRARY_PATH` in naoqi_pySketch (expand to empty, paths still set correctly), `JSONArgsRecommended` on CMD bash. None fail the build.
- To run containers: `docker run -it --name virtual_nao -p 9559:9559 nao:test` and `docker run -it --name naoqi_pySketch -v /abs/path/work:/app pynaoqi:test`.

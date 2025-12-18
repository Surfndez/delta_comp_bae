# Delta components BAE

## :pushpin: Short Description

This repository contains the sourcecode of the Delta BAE project.
It receives streams of several cameras, dynamically applies overlays and displays them with as low latency as possible.
Several settings can be configured in a web interface.


## :rocket: Usage Guide

```bash
# step 1: start the docker container with nats message broker
docker run --name nats --rm -it -p 4222:4222 -p 8222:8222 -p 8080:8080 -v $(pwd)/nats.conf:/nats.conf nats --http_port 8222 -c nats.conf

# step 2: start the server
uv run server.py

# step 3: start the main application with the driver display
python3 main_numpy.py

wmctrl -r "Driver_Window" -b toggle,fullscreen,above,maximized_vert,maximized_horz
```

### Setup for main_numpy.py
```bash
usermod -a -G gpio bae
apt install nvidia-jetpack deepstream-7.1
apt install python3-pip python3-opencv
pip3 install fastapi faststream[nats] websockets
pip3 install cupy-cuda12x "numpy<2"
PATH=$PATH:/usr/local/cuda-12.6/bin pip3 install pynvjpeg

optional:
pip3 install namedthreads
```

### :sparkles: Key Features

- Receive several camera streams
- Low latency processing
- Apply dynamic overlays
- Web interface for configuration
- Broadcast of camera stream over network
- On-demand Recording of main driver display



## :triangular_ruler: Architecture

This repository is structured as follows:
- `application/`: Contains the main application code for handling camera streams, overlays, and display.
- `application/server.py`: The server component that manages communication and configuration.
- `application/main_numpy.py`: The main application script that initializes the camera streams and display.
- `frontend/`: Contains the web interface code for configuring settings.
- NATS message broker is used for communication between components.


## :bust_in_silhouette: Repository Maintainer

This code is maintained by Andreas.

In case of emergency ( :bug: bugs or :coffee: coffee shortages), please contact me directly.

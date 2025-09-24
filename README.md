# Delta components

## Application

### Starting the application
To start the application, run the following command:

```bash
uv run server.py
```

### Run NATS message broker

```bash
docker run --name nats --rm -it -p 4222:4222 -p 8222:8222 -p 8080:8080 -v $(pwd)/nats.conf:/nats.conf nats --http_port 8222 -c nats.conf
```


# Prequirements

## Python packages

```bash
export PATH=/usr/local/cuda/bin${PATH:+:${PATH}}
pip3 install pynvjpeg
pip3 install nvidia-nvimgcodec-tegra-cu12
pip3 install nvidia-nvcomp-cu12
```

#!/bin/bash

sleep 3
while [ "$(netstat -tulpen 2>/dev/null | grep "0.0.0.0:8888" | wc -l)" != "1" ]; do sleep 1; done
xrandr -s 1280x800
cd /usr/local/share/bae/application/
python3 main_numpy.py

#!/bin/bash
julia engine.jl &
exec /opt/venv/bin/python app.py
